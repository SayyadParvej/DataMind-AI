
from pathlib import Path
from itertools import combinations

import duckdb

from app.services.duckdb_manager import get_duckdb_connection


def _quote_identifier(identifier: str) -> str:
    """Safely quote a DuckDB SQL identifier."""
    return '"' + identifier.replace('"', '""') + '"'


def _safe_number(value):
    if value is None:
        return None

    result = float(value)

    if not (-float("inf") < result < float("inf")):
        return None

    return result


def analyze_parquet_correlations(
    parquet_path: str | Path,
    numerical_columns: list[str],
) -> dict:
    """
    Calculate Pearson and Spearman correlations directly from Parquet.

    Pairwise valid observations are used for both correlation methods.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError("Dataset Parquet file was not found.")

    empty_result = {
        "pearson": {},
        "spearman": {},
        "strong_relationships": [],
    }

    if len(numerical_columns) < 2:
        return empty_result

    # Avoid accidentally generating thousands of expensive pairwise
    # queries for extremely wide datasets.
    if len(numerical_columns) > 50:
        raise ValueError(
            "Correlation analysis supports a maximum of 50 numerical "
            "columns at this stage."
        )

    connection = get_duckdb_connection()

    try:
        pearson = {
            column: {other: None for other in numerical_columns}
            for column in numerical_columns
        }

        spearman = {
            column: {other: None for other in numerical_columns}
            for column in numerical_columns
        }

        strong_relationships = []

        for column_1, column_2 in combinations(
            numerical_columns,
            2,
        ):
            col_1 = _quote_identifier(column_1)
            col_2 = _quote_identifier(column_2)

            query = f"""
                WITH valid_data AS (
                    SELECT
                        TRY_CAST({col_1} AS DOUBLE) AS x,
                        TRY_CAST({col_2} AS DOUBLE) AS y
                    FROM read_parquet(?)
                    WHERE
                        TRY_CAST({col_1} AS DOUBLE) IS NOT NULL
                        AND TRY_CAST({col_2} AS DOUBLE) IS NOT NULL
                ),
                ranked_data AS (
                    SELECT
                        x,
                        y,
                        RANK() OVER (ORDER BY x) AS rank_x,
                        RANK() OVER (ORDER BY y) AS rank_y
                    FROM valid_data
                )
                SELECT
                    COUNT(*),
                    CORR(x, y),
                    CORR(rank_x, rank_y)
                FROM ranked_data
            """

            count, pearson_value, spearman_value = (
                connection.execute(
                    query,
                    [str(parquet_path)],
                ).fetchone()
            )

            if count < 3:
                continue

            pearson_value = _safe_number(pearson_value)
            spearman_value = _safe_number(spearman_value)

            pearson[column_1][column_2] = pearson_value
            pearson[column_2][column_1] = pearson_value

            spearman[column_1][column_2] = spearman_value
            spearman[column_2][column_1] = spearman_value

            if (
                pearson_value is not None
                and abs(pearson_value) >= 0.70
            ):
                strong_relationships.append({
                    "column_1": column_1,
                    "column_2": column_2,
                    "pearson": pearson_value,
                    "spearman": spearman_value,
                    "relationship": (
                        "positive"
                        if pearson_value > 0
                        else "negative"
                    ),
                })

        for column in numerical_columns:
            pearson[column][column] = 1.0
            spearman[column][column] = 1.0

        return {
            "pearson": pearson,
            "spearman": spearman,
            "strong_relationships": strong_relationships,
        }

    finally:
        connection.close()
