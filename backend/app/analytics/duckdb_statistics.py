
from pathlib import Path

import duckdb

from app.services.duckdb_manager import get_duckdb_connection


def _quote_identifier(identifier: str) -> str:
    """Safely quote a DuckDB SQL identifier."""
    return '"' + identifier.replace('"', '""') + '"'


def _safe_number(value):
    """Convert DuckDB numeric values into JSON-safe Python values."""
    if value is None:
        return None

    result = float(value)

    if not (-float("inf") < result < float("inf")):
        return None

    return result


def analyze_parquet_numerical_columns(
    parquet_path: str | Path,
    numerical_columns: list[str],
) -> dict:
    """
    Calculate descriptive statistics directly from a Parquet dataset
    using DuckDB, without loading the complete dataset into Pandas.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError("Dataset Parquet file was not found.")

    if not numerical_columns:
        return {}

    connection = get_duckdb_connection()

    try:
        expressions = []

        for index, column in enumerate(numerical_columns):
            quoted = _quote_identifier(column)
            numeric = f"TRY_CAST({quoted} AS DOUBLE)"

            expressions.extend([
                f"COUNT({numeric}) AS count_{index}",
                f"AVG({numeric}) AS mean_{index}",
                f"MEDIAN({numeric}) AS median_{index}",
                f"MODE({numeric}) AS mode_{index}",
                f"STDDEV_SAMP({numeric}) AS std_dev_{index}",
                f"VAR_SAMP({numeric}) AS variance_{index}",
                f"MIN({numeric}) AS min_{index}",
                f"MAX({numeric}) AS max_{index}",
                f"QUANTILE_CONT({numeric}, 0.25) AS q1_{index}",
                f"QUANTILE_CONT({numeric}, 0.75) AS q3_{index}",
                f"SKEWNESS({numeric}) AS skew_{index}",
                f"KURTOSIS({numeric}) AS kurtosis_{index}",
            ])

        query = (
            "SELECT "
            + ", ".join(expressions)
            + " FROM read_parquet(?)"
        )

        row = connection.execute(
            query,
            [str(parquet_path)],
        ).fetchone()

        results = {}

        for index, column in enumerate(numerical_columns):
            offset = index * 12

            count = int(row[offset] or 0)

            if count == 0:
                continue

            results[column] = {
                "count": count,
                "mean": _safe_number(row[offset + 1]),
                "median": _safe_number(row[offset + 2]),
                "mode": _safe_number(row[offset + 3]),
                "std_dev": _safe_number(row[offset + 4]),
                "variance": _safe_number(row[offset + 5]),
                "min": _safe_number(row[offset + 6]),
                "max": _safe_number(row[offset + 7]),
                "q1": _safe_number(row[offset + 8]),
                "q3": _safe_number(row[offset + 9]),
                "skew": _safe_number(row[offset + 10]),
                "kurtosis": _safe_number(row[offset + 11]),
            }

        return results

    finally:
        connection.close()
