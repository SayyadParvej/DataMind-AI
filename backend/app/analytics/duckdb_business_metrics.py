
from pathlib import Path

import duckdb

from app.services.duckdb_manager import get_duckdb_connection


SALES_HINTS = {
    "sales", "sale", "revenue", "total_sales", "total_revenue",
    "amount", "total_amount", "order_value",
}

PROFIT_HINTS = {
    "profit", "net_profit", "gross_profit", "earnings",
}

QUANTITY_HINTS = {
    "quantity", "qty", "units", "units_sold", "order_quantity",
}

PRODUCT_HINTS = {
    "product", "product_name", "item", "item_name",
    "product_category",
}

REGION_HINTS = {
    "region", "state", "city", "country", "location",
    "territory",
}

DATE_HINTS = {
    "date", "order_date", "sales_date", "transaction_date",
    "created_at", "timestamp",
}


def _quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _normalize_column_name(name: str) -> str:
    import re

    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")


def _find_matching_column(columns, hints):
    for column in columns:
        if _normalize_column_name(column) in hints:
            return column
    return None


def _safe_number(value):
    if value is None:
        return None

    result = float(value)

    if not (-float("inf") < result < float("inf")):
        return None

    return result


def _group_metrics(
    connection,
    parquet_path,
    group_column,
    sales_column,
    profit_column,
    quantity_column,
    limit=100,
):
    if not group_column:
        return []

    group = _quote_identifier(group_column)

    expressions = [
        f"COALESCE(CAST({group} AS VARCHAR), 'Unknown') AS group_name"
    ]

    if sales_column:
        expressions.append(
            f"SUM(TRY_CAST({_quote_identifier(sales_column)} AS DOUBLE)) AS total_sales"
        )

    if profit_column:
        expressions.append(
            f"SUM(TRY_CAST({_quote_identifier(profit_column)} AS DOUBLE)) AS total_profit"
        )

    if quantity_column:
        expressions.append(
            f"SUM(TRY_CAST({_quote_identifier(quantity_column)} AS DOUBLE)) AS total_quantity"
        )

    if sales_column and profit_column:
        sales = _quote_identifier(sales_column)
        profit = _quote_identifier(profit_column)

        expressions.append(
            f"""
            CASE
                WHEN SUM(TRY_CAST({sales} AS DOUBLE)) = 0 THEN NULL
                ELSE (
                    SUM(TRY_CAST({profit} AS DOUBLE))
                    / SUM(TRY_CAST({sales} AS DOUBLE))
                ) * 100
            END AS profit_margin
            """
        )

    query = f"""
        SELECT {", ".join(expressions)}
        FROM read_parquet(?)
        GROUP BY {group}
        ORDER BY
            {"total_sales DESC NULLS LAST" if sales_column else "group_name ASC"}
        LIMIT ?
    """

    rows = connection.execute(
        query,
        [str(parquet_path), limit],
    ).fetchall()

    columns = [
        description[0]
        for description in connection.description
    ]

    results = []

    for row in rows:
        item = {}

        for index, name in enumerate(columns):
            value = row[index]

            if name in ("total_sales", "total_profit", "total_quantity", "profit_margin"):
                value = _safe_number(value)

            item[name] = value

        results.append(item)

    return results


def analyze_parquet_business_metrics(
    parquet_path: str | Path,
    column_types: dict,
) -> dict:
    """Calculate business metrics directly from Parquet."""

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError("Dataset Parquet file was not found.")

    connection = get_duckdb_connection()

    try:
        columns = (
            column_types.get("numerical", [])
            + column_types.get("categorical", [])
            + column_types.get("datetime", [])
        )

        sales_column = _find_matching_column(columns, SALES_HINTS)
        profit_column = _find_matching_column(columns, PROFIT_HINTS)
        quantity_column = _find_matching_column(columns, QUANTITY_HINTS)
        product_column = _find_matching_column(columns, PRODUCT_HINTS)
        region_column = _find_matching_column(columns, REGION_HINTS)
        date_column = _find_matching_column(columns, DATE_HINTS)

        detected_columns = {
            "sales": sales_column,
            "profit": profit_column,
            "quantity": quantity_column,
            "product": product_column,
            "region": region_column,
            "date": date_column,
        }

        overall = {
            "total_sales": None,
            "total_profit": None,
            "total_quantity": None,
            "profit_margin": None,
        }

        if sales_column or profit_column or quantity_column:
            expressions = []

            for key, column in (
                ("total_sales", sales_column),
                ("total_profit", profit_column),
                ("total_quantity", quantity_column),
            ):
                if column:
                    expressions.append(
                        f"SUM(TRY_CAST({_quote_identifier(column)} AS DOUBLE)) AS {key}"
                    )
                else:
                    expressions.append(f"NULL AS {key}")

            if sales_column and profit_column:
                sales = _quote_identifier(sales_column)
                profit = _quote_identifier(profit_column)

                expressions.append(
                    f"""
                    CASE
                        WHEN SUM(TRY_CAST({sales} AS DOUBLE)) = 0 THEN NULL
                        ELSE (
                            SUM(TRY_CAST({profit} AS DOUBLE))
                            / SUM(TRY_CAST({sales} AS DOUBLE))
                        ) * 100
                    END AS profit_margin
                    """
                )
            else:
                expressions.append("NULL AS profit_margin")

            row = connection.execute(
                f"SELECT {', '.join(expressions)} FROM read_parquet(?)",
                [str(parquet_path)],
            ).fetchone()

            for index, key in enumerate(overall):
                overall[key] = _safe_number(row[index])

        sales_by_product = _group_metrics(
            connection, parquet_path, product_column,
            sales_column, None, quantity_column,
        )

        sales_by_region = _group_metrics(
            connection, parquet_path, region_column,
            sales_column, None, quantity_column,
        )

        profit_by_product = _group_metrics(
            connection, parquet_path, product_column,
            None, profit_column, None,
        )

        profit_by_region = _group_metrics(
            connection, parquet_path, region_column,
            None, profit_column, None,
        )

        margin_by_product = _group_metrics(
            connection, parquet_path, product_column,
            sales_column, profit_column, None,
        )

        margin_by_region = _group_metrics(
            connection, parquet_path, region_column,
            sales_column, profit_column, None,
        )

        sales_trend = []

        if sales_column and date_column:
            date = _quote_identifier(date_column)
            sales = _quote_identifier(sales_column)

            rows = connection.execute(
                f"""
                SELECT
                    CAST(TRY_CAST({date} AS TIMESTAMP) AS DATE) AS date,
                    SUM(TRY_CAST({sales} AS DOUBLE)) AS sales
                FROM read_parquet(?)
                WHERE
                    TRY_CAST({date} AS TIMESTAMP) IS NOT NULL
                GROUP BY date
                ORDER BY date
                LIMIT 1000
                """,
                [str(parquet_path)],
            ).fetchall()

            sales_trend = [
                {
                    "date": str(row[0]),
                    "sales": _safe_number(row[1]),
                }
                for row in rows
            ]

        available_metrics = [
            name
            for name, column in detected_columns.items()
            if column is not None
        ]

        return {
            "detected_columns": detected_columns,
            "overall": overall,
            "sales_by_product": sales_by_product,
            "sales_by_region": sales_by_region,
            "profit_by_product": profit_by_product,
            "profit_by_region": profit_by_region,
            "profit_margin_by_product": margin_by_product,
            "profit_margin_by_region": margin_by_region,
            "sales_trend": sales_trend,
            "available_metrics": available_metrics,
        }

    finally:
        connection.close()
