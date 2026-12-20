
import re
from pathlib import Path

import duckdb

from app.services.duckdb_manager import get_duckdb_connection


DATE_NAME_HINTS = (
    "date",
    "time",
    "timestamp",
    "created_at",
    "updated_at",
    "datetime"
)

ID_NAME_PATTERN = re.compile(
    r"(^id$|_id$|^id_|uuid|identifier|customer_id|"
    r"order_id|transaction_id)",
    re.IGNORECASE
)


def quote_identifier(identifier: str) -> str:
    """Safely quote a SQL identifier."""

    return '"' + identifier.replace('"', '""') + '"'


def classify_parquet_columns(
    parquet_path: str | Path
) -> dict:
    """
    Detect column types directly from Parquet using DuckDB.

    Preserves the classification rules used by the existing
    Pandas column detector.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError(
            "Dataset Parquet file was not found."
        )

    connection = get_duckdb_connection()

    try:
        schema = connection.execute(
            "DESCRIBE SELECT * FROM read_parquet(?)",
            [str(parquet_path)]
        ).fetchall()

        if not schema:
            raise ValueError(
                "Dataset does not contain any columns."
            )

        columns = [
            {
                "name": row[0],
                "data_type": row[1].upper().strip()
            }
            for row in schema
        ]

        expressions = []

        for index, column in enumerate(columns):

            name = column["name"]
            quoted = quote_identifier(name)
            data_type = column["data_type"]

            expressions.append(
                f"COUNT({quoted}) AS non_null_{index}"
            )

            expressions.append(
                f"COUNT(DISTINCT {quoted}) AS unique_{index}"
            )

            expressions.append(
                f"""
                COUNT(*) FILTER (
                    WHERE TRY_CAST(
                        {quoted} AS DOUBLE
                    ) IS NOT NULL
                ) AS numeric_{index}
                """
            )

            expressions.append(
                f"""
                COUNT(*) FILTER (
                    WHERE REGEXP_MATCHES(
                        CAST({quoted} AS VARCHAR),
                        '[-/:]|T[0-9]{{2}}:'
                    )
                ) AS date_pattern_{index}
                """
            )

            expressions.append(
                f"""
                COUNT(*) FILTER (
                    WHERE TRY_CAST(
                        {quoted} AS TIMESTAMP
                    ) IS NOT NULL
                ) AS parsed_date_{index}
                """
            )

        query = (
            "SELECT "
            + ", ".join(expressions)
            + " FROM read_parquet(?)"
        )

        aggregate = connection.execute(
            query,
            [str(parquet_path)]
        ).fetchone()

        result = {
            "numerical": [],
            "categorical": [],
            "datetime": [],
            "boolean": [],
            "identifier": [],
            "high_cardinality": []
        }

        for index, column in enumerate(columns):

            name = column["name"]
            data_type = column["data_type"]

            non_null = int(aggregate[index * 5])
            unique = int(aggregate[index * 5 + 1])
            numeric_count = int(aggregate[index * 5 + 2])
            date_pattern_count = int(aggregate[index * 5 + 3])
            parsed_date_count = int(aggregate[index * 5 + 4])

            if non_null == 0:
                result["categorical"].append(name)
                continue

            unique_ratio = unique / non_null

            # 1. Identifier detection
            if (
                ID_NAME_PATTERN.search(name.lower())
                or (
                    non_null >= 20
                    and unique_ratio >= 0.98
                )
            ):
                result["identifier"].append(name)
                continue

            # 2. Native date/time detection
            if (
                data_type == "DATE"
                or data_type.startswith("TIMESTAMP")
                or data_type.startswith("TIME")
            ):
                result["datetime"].append(name)
                continue

            # 3. Boolean detection
            if data_type in ("BOOLEAN", "BOOL"):
                result["boolean"].append(name)
                continue

            # 4. Date detection for string columns
            name_lower = name.lower()

            has_date_name = any(
                hint in name_lower
                for hint in DATE_NAME_HINTS
            )

            has_date_pattern = (
                date_pattern_count / non_null >= 0.50
            )

            if has_date_name or has_date_pattern:

                success_ratio = (
                    parsed_date_count / non_null
                )

                threshold = (
                    0.70
                    if has_date_name
                    else 0.90
                )

                if success_ratio >= threshold:
                    result["datetime"].append(name)
                    continue

            # 5. Native numerical detection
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
                "DECIMAL"
            )

            if data_type.startswith(numeric_types):
                result["numerical"].append(name)
                continue

            # 6. Numerical values stored as strings
            numeric_ratio = numeric_count / non_null

            if numeric_ratio >= 0.95:
                result["numerical"].append(name)
                continue

            # 7. Categorical detection
            result["categorical"].append(name)

            # 8. High-cardinality detection
            if unique > 20 and unique_ratio > 0.50:
                result["high_cardinality"].append(name)

        return result

    finally:
        connection.close()
