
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


def detect_parquet_outliers(
    parquet_path: str | Path,
    numerical_columns: list[str],
) -> dict:
    """
    Detect numerical outliers using the IQR method directly in DuckDB.
    Returns the same general structure as the existing Pandas outlier
    detector.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError("Dataset Parquet file was not found.")

    if not numerical_columns:
        return {}

    connection = get_duckdb_connection()

    try:
        results = {}

        for column in numerical_columns:
            quoted = _quote_identifier(column)
            numeric = f"TRY_CAST({quoted} AS DOUBLE)"

            summary = connection.execute(
                f"""
                SELECT
                    COUNT({numeric}),
                    QUANTILE_CONT({numeric}, 0.25),
                    QUANTILE_CONT({numeric}, 0.75)
                FROM read_parquet(?)
                """,
                [str(parquet_path)],
            ).fetchone()

            count = int(summary[0] or 0)

            if count < 4:
                continue

            q1 = summary[1]
            q3 = summary[2]

            if q1 is None or q3 is None:
                continue

            iqr = float(q3) - float(q1)

            if iqr == 0:
                results[column] = {
                    "outlier_count": 0,
                    "outlier_percentage": 0.0,
                    "lower_bound": _safe_number(q1),
                    "upper_bound": _safe_number(q3),
                    "outlier_values": [],
                }
                continue

            lower_bound = float(q1) - (1.5 * iqr)
            upper_bound = float(q3) + (1.5 * iqr)

            outlier_query = f"""
                SELECT
                    COUNT(*) FILTER (
                        WHERE {numeric} < ?
                        OR {numeric} > ?
                    ),
                    LIST({numeric} ORDER BY {numeric})
                        FILTER (
                            WHERE {numeric} < ?
                            OR {numeric} > ?
                        )
                FROM read_parquet(?)
            """

            outlier_result = connection.execute(
                outlier_query,
                [
                    lower_bound,
                    upper_bound,
                    lower_bound,
                    upper_bound,
                    str(parquet_path),
                ],
            ).fetchone()

            outlier_count = int(outlier_result[0] or 0)

            # Keep the API response bounded even when many outliers exist.
            outlier_values = (outlier_result[1] or [])[:10]

            results[column] = {
                "outlier_count": outlier_count,
                "outlier_percentage": round(
                    (outlier_count / count) * 100,
                    2,
                ),
                "lower_bound": _safe_number(lower_bound),
                "upper_bound": _safe_number(upper_bound),
                "outlier_values": [
                    _safe_number(value)
                    for value in outlier_values
                ],
            }

        return results

    finally:
        connection.close()
