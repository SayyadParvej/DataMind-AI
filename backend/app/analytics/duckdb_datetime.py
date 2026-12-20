
from pathlib import Path

import duckdb

from app.services.duckdb_manager import get_duckdb_connection


def _quote_identifier(identifier: str) -> str:
    """Safely quote a DuckDB SQL identifier."""
    return '"' + identifier.replace('"', '""') + '"'


def analyze_parquet_datetime_columns(
    parquet_path: str | Path,
    datetime_columns: list[str],
) -> dict:
    """
    Analyze datetime columns directly from Parquet using DuckDB.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError("Dataset Parquet file was not found.")

    if not datetime_columns:
        return {}

    connection = get_duckdb_connection()

    try:
        results = {}

        for column in datetime_columns:
            quoted = _quote_identifier(column)
            timestamp = f"TRY_CAST({quoted} AS TIMESTAMP)"

            query = f"""
                SELECT
                    MIN({timestamp}),
                    MAX({timestamp}),
                    COUNT({timestamp}),
                    COUNT(DISTINCT {timestamp})
                FROM read_parquet(?)
            """

            earliest, latest, valid_dates, unique_dates = (
                connection.execute(
                    query,
                    [str(parquet_path)],
                ).fetchone()
            )

            if not valid_dates:
                continue

            results[column] = {
                "earliest": str(earliest),
                "latest": str(latest),
                "valid_dates": int(valid_dates),
                "unique_dates": int(unique_dates),
            }

        return results

    finally:
        connection.close()
