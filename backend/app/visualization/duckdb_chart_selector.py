
from itertools import combinations
from pathlib import Path

import duckdb

from app.services.duckdb_manager import get_duckdb_connection

from app.analytics.duckdb_column_detector import classify_parquet_columns


MAX_RECOMMENDATIONS = 12
MAX_CATEGORY_COUNT = 30


def _quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _get_category_counts(
    parquet_path: Path,
    categorical_columns: list[str],
) -> dict:
    """Calculate distinct category counts in one DuckDB query."""

    if not categorical_columns:
        return {}

    expressions = []

    for index, column in enumerate(categorical_columns):
        quoted = _quote_identifier(column)
        expressions.append(
            f"COUNT(DISTINCT {quoted}) AS unique_{index}"
        )

    connection = get_duckdb_connection()

    try:
        query = (
            "SELECT "
            + ", ".join(expressions)
            + " FROM read_parquet(?)"
        )

        row = connection.execute(
            query,
            [str(parquet_path)],
        ).fetchone()

        return {
            column: int(row[index] or 0)
            for index, column in enumerate(categorical_columns)
        }

    finally:
        connection.close()


def generate_parquet_chart_recommendations(
    parquet_path: str | Path,
    column_types: dict | None = None,
) -> list:
    """
    Generate chart recommendations using cached column classifications
    when available.
    """

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError("Dataset Parquet file was not found.")

    if column_types is None:
        column_types = classify_parquet_columns(parquet_path)

    numerical_columns = column_types.get("numerical", [])
    categorical_columns = column_types.get("categorical", [])
    datetime_columns = column_types.get("datetime", [])

    recommendations = []

    def add_chart(
        chart_type: str,
        title: str,
        x_axis: str | None,
        y_axis: str | None,
        description: str,
        reason: str,
    ):
        if len(recommendations) >= MAX_RECOMMENDATIONS:
            return

        recommendations.append({
            "chart_id": f"chart_{len(recommendations) + 1}",
            "chart_type": chart_type,
            "title": title,
            "x_axis": x_axis,
            "y_axis": y_axis,
            "description": description,
            "reason": reason,
        })

    # 1. Line charts: datetime + numerical columns.

    for date_column in datetime_columns:
        for numerical_column in numerical_columns[:3]:
            add_chart(
                chart_type="line",
                title=f"{numerical_column} Over Time",
                x_axis=date_column,
                y_axis=numerical_column,
                description=(
                    f"Shows how {numerical_column} changes over time."
                ),
                reason=(
                    "A datetime column and a numerical column are available."
                ),
            )

    # 2. Bar charts: categorical + numerical columns.

    category_counts = _get_category_counts(
        parquet_path,
        categorical_columns,
    )

    for categorical_column in categorical_columns:
        unique_count = category_counts.get(categorical_column, 0)

        if unique_count == 0 or unique_count > MAX_CATEGORY_COUNT:
            continue

        for numerical_column in numerical_columns[:3]:
            add_chart(
                chart_type="bar",
                title=f"{numerical_column} by {categorical_column}",
                x_axis=categorical_column,
                y_axis=numerical_column,
                description=(
                    f"Compares {numerical_column} across "
                    f"different {categorical_column} groups."
                ),
                reason=(
                    "A categorical column can group a numerical measure."
                ),
            )

    # 3. Histograms: numerical distributions.

    for numerical_column in numerical_columns[:4]:
        add_chart(
            chart_type="histogram",
            title=f"Distribution of {numerical_column}",
            x_axis=numerical_column,
            y_axis=None,
            description=(
                f"Displays the distribution and frequency "
                f"of {numerical_column}."
            ),
            reason=(
                "Histograms help understand numerical data distributions."
            ),
        )

    # 4. Scatter charts: numerical relationships.

    for first_column, second_column in combinations(
        numerical_columns,
        2,
    ):
        if len(recommendations) >= MAX_RECOMMENDATIONS:
            break

        add_chart(
            chart_type="scatter",
            title=f"{first_column} vs {second_column}",
            x_axis=first_column,
            y_axis=second_column,
            description=(
                f"Shows the relationship between "
                f"{first_column} and {second_column}."
            ),
            reason=(
                "Two numerical columns can be compared using a scatter plot."
            ),
        )

        if len(recommendations) >= MAX_RECOMMENDATIONS:
            break

    # 5. Box plots: numerical spread.

    for numerical_column in numerical_columns[:3]:
        add_chart(
            chart_type="box",
            title=f"Box Plot of {numerical_column}",
            x_axis=None,
            y_axis=numerical_column,
            description=(
                f"Shows the spread, median, quartiles "
                f"and potential outliers of {numerical_column}."
            ),
            reason=(
                "Box plots help understand numerical spread "
                "and identify potential outliers."
            ),
        )

    # 6. Correlation heatmap.

    if len(numerical_columns) >= 2:
        add_chart(
            chart_type="heatmap",
            title="Numerical Correlation Heatmap",
            x_axis=None,
            y_axis=None,
            description=(
                "Visualizes correlations between numerical columns."
            ),
            reason=(
                "Multiple numerical columns are available "
                "for correlation analysis."
            ),
        )

    return recommendations
