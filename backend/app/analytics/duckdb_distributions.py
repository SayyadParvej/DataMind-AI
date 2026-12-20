
from pathlib import Path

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


def analyze_parquet_distributions(
    parquet_path: str | Path,
    numerical_columns: list[str],
    categorical_columns: list[str],
    top_n: int = 10,
) -> dict:
    """
    Calculate numerical histograms and categorical frequency
    distributions directly from Parquet using DuckDB.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError("Dataset Parquet file was not found.")

    connection = get_duckdb_connection()

    try:
        numerical_results = {}
        categorical_results = {}

        # Numerical distributions
        for column in numerical_columns:
            quoted = _quote_identifier(column)
            numeric = f"TRY_CAST({quoted} AS DOUBLE)"

            summary = connection.execute(
                f"""
                SELECT
                    COUNT({numeric}),
                    COUNT(DISTINCT {numeric}),
                    MIN({numeric}),
                    MAX({numeric})
                FROM read_parquet(?)
                """,
                [str(parquet_path)],
            ).fetchone()

            count = int(summary[0] or 0)
            unique_count = int(summary[1] or 0)
            minimum = summary[2]
            maximum = summary[3]

            if count == 0:
                continue

            bin_count = min(10, max(1, unique_count))

            if minimum == maximum:
                numerical_results[column] = {
                    "bin_edges": [
                        _safe_number(minimum),
                        _safe_number(maximum),
                    ],
                    "frequencies": [count],
                }
                continue

            width = (maximum - minimum) / bin_count

            histogram = connection.execute(
                f"""
                SELECT
                    LEAST(
                        CAST(FLOOR(
                            ({numeric} - ?) / ?
                        ) AS INTEGER),
                        ?
                    ) AS bin_index,
                    COUNT(*) AS frequency
                FROM read_parquet(?)
                WHERE {numeric} IS NOT NULL
                GROUP BY bin_index
                ORDER BY bin_index
                """,
                [
                    minimum,
                    width,
                    bin_count - 1,
                    str(parquet_path),
                ],
            ).fetchall()

            frequencies = [0] * bin_count

            for bin_index, frequency in histogram:
                if bin_index is not None and 0 <= bin_index < bin_count:
                    frequencies[bin_index] = int(frequency)

            bin_edges = [
                _safe_number(minimum + (width * index))
                for index in range(bin_count + 1)
            ]

            # Ensure the final edge matches the exact maximum.
            bin_edges[-1] = _safe_number(maximum)

            numerical_results[column] = {
                "bin_edges": bin_edges,
                "frequencies": frequencies,
            }

        # Categorical distributions
        for column in categorical_columns:
            quoted = _quote_identifier(column)

            query = f"""
                SELECT
                    CAST({quoted} AS VARCHAR) AS category,
                    COUNT(*) AS frequency
                FROM read_parquet(?)
                WHERE {quoted} IS NOT NULL
                GROUP BY category
                ORDER BY frequency DESC, category ASC
                LIMIT ?
            """

            rows = connection.execute(
                query,
                [str(parquet_path), top_n],
            ).fetchall()

            total_count = connection.execute(
                f"""
                SELECT COUNT({quoted})
                FROM read_parquet(?)
                """,
                [str(parquet_path)],
            ).fetchone()[0]

            categories = []

            for category, frequency in rows:
                frequency = int(frequency)

                categories.append({
                    "value": category,
                    "count": frequency,
                    "percentage": round(
                        (frequency / total_count) * 100,
                        2,
                    ) if total_count else 0.0,
                })

            categorical_results[column] = categories

        return {
            "numerical": numerical_results,
            "categorical": categorical_results,
        }

    finally:
        connection.close()
