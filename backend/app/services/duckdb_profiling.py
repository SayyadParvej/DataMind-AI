
from pathlib import Path

import duckdb

from app.services.duckdb_manager import get_duckdb_connection


def _quote_identifier(identifier: str) -> str:
    """Safely quote a DuckDB SQL identifier."""
    return '"' + identifier.replace('"', '""') + '"'


def _classify_column_type(data_type: str) -> str:
    """Classify a DuckDB column type."""

    normalized = data_type.upper().strip()

    numeric_types = (
        "TINYINT",
        "SMALLINT",
        "INTEGER",
        "BIGINT",
        "HUGEINT",
        "UTINYINT",
        "USMALLINT",
        "UINTEGER",
        "UBIGINT",
        "UHUGEINT",
        "FLOAT",
        "REAL",
        "DOUBLE",
        "DECIMAL",
    )

    if normalized.startswith(numeric_types):
        return "numerical"

    if (
        normalized == "BOOLEAN"
        or normalized == "BOOL"
    ):
        return "boolean"

    if (
        normalized == "DATE"
        or normalized.startswith("TIMESTAMP")
    ):
        return "datetime"

    if normalized in ("TIME", "TIME WITH TIME ZONE"):
        return "datetime"

    return "categorical"


def profile_parquet_dataset(
    parquet_path: str | Path
) -> dict:
    """
    Profile a Parquet dataset directly through DuckDB.

    The complete dataset is not loaded into Pandas.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(
            "Dataset Parquet file was not found."
        )

    connection = get_duckdb_connection()

    try:
        # Discover column names and data types.
        schema = connection.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)",
            [str(parquet_path)]
        ).fetchall()

        if not schema:
            raise ValueError(
                "The dataset does not contain any columns."
            )

        columns = [
            {
                "name": row[0],
                "data_type": row[1]
            }
            for row in schema
        ]

        # Build aggregate expressions for every column.
        expressions = ["COUNT(*) AS total_rows"]

        for index, column in enumerate(columns):
            quoted_column = _quote_identifier(
                column["name"]
            )

            expressions.extend([
                (
                    f"COUNT({quoted_column}) "
                    f"AS non_null_{index}"
                ),
                (
                    f"COUNT(DISTINCT {quoted_column}) "
                    f"AS unique_{index}"
                )
            ])

        query = (
            "SELECT "
            + ", ".join(expressions)
            + " FROM read_parquet(?)"
        )

        aggregate_result = connection.execute(
            query,
            [str(parquet_path)]
        ).fetchone()

        total_rows = int(aggregate_result[0])
        total_columns = len(columns)

        column_profiles = []

        numerical_columns = []
        categorical_columns = []
        datetime_columns = []
        boolean_columns = []

        total_missing_values = 0

        for index, column in enumerate(columns):
            non_null_count = int(
                aggregate_result[1 + (index * 2)]
            )

            unique_values = int(
                aggregate_result[2 + (index * 2)]
            )

            missing_count = (
                total_rows - non_null_count
            )

            missing_percentage = (
                round(
                    (missing_count / total_rows) * 100,
                    2
                )
                if total_rows > 0
                else 0.0
            )

            classification = _classify_column_type(
                column["data_type"]
            )

            if classification == "numerical":
                numerical_columns.append(column["name"])

            elif classification == "datetime":
                datetime_columns.append(column["name"])

            elif classification == "boolean":
                boolean_columns.append(column["name"])

            else:
                categorical_columns.append(column["name"])

            total_missing_values += missing_count

            column_profiles.append({
                "column_name": column["name"],
                "data_type": column["data_type"],
                "non_null_count": non_null_count,
                "missing_count": missing_count,
                "missing_percentage": missing_percentage,
                "unique_values": unique_values
            })

        # Count exact duplicate rows.
        distinct_rows = connection.execute(
            """
            SELECT COUNT(*)
            FROM (
                SELECT DISTINCT *
                FROM read_parquet(?)
            ) AS distinct_rows
            """,
            [str(parquet_path)]
        ).fetchone()[0]

        duplicate_rows = (
            total_rows - int(distinct_rows)
        )

        return {
            "overview": {
                "total_rows": total_rows,
                "total_columns": total_columns,
                "duplicate_rows": duplicate_rows,
                "total_missing_values": total_missing_values
            },

            "column_types": {
                "numerical": numerical_columns,
                "categorical": categorical_columns,
                "datetime": datetime_columns,
                "boolean": boolean_columns
            },

            "columns": column_profiles
        }

    finally:
        connection.close()
