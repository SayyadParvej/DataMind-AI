
import json
from pathlib import Path

import duckdb

from app.services.duckdb_manager import get_duckdb_connection
import pandas as pd
import plotly.express as px

from app.analytics.duckdb_column_detector import classify_parquet_columns
from app.analytics.duckdb_correlation import analyze_parquet_correlations


SUPPORTED_CHART_TYPES = {
    "line",
    "bar",
    "histogram",
    "scatter",
    "box",
    "heatmap",
}

MAX_CHART_POINTS = 5000
HISTOGRAM_BINS = 20


def _quote_identifier(identifier: str) -> str:
    return '"' + identifier.replace('"', '""') + '"'


def _fetch_chart_data(
    parquet_path: Path,
    recommendation: dict,
) -> pd.DataFrame:
    """Fetch bounded or aggregated chart data using DuckDB."""

    chart_type = recommendation.get("chart_type")
    x_axis = recommendation.get("x_axis")
    y_axis = recommendation.get("y_axis")

    connection = get_duckdb_connection()

    try:

        if chart_type == "line":
            x = _quote_identifier(x_axis)
            y = _quote_identifier(y_axis)

            query = f"""
                WITH source AS (
                    SELECT
                        TRY_CAST({x} AS TIMESTAMP) AS chart_date,
                        TRY_CAST({y} AS DOUBLE) AS chart_value
                    FROM read_parquet(?)
                    WHERE
                        TRY_CAST({x} AS TIMESTAMP) IS NOT NULL
                        AND TRY_CAST({y} AS DOUBLE) IS NOT NULL
                ),
                date_range AS (
                    SELECT
                        MIN(chart_date) AS min_date,
                        MAX(chart_date) AS max_date,
                        COUNT(DISTINCT chart_date) AS date_count
                    FROM source
                ),
                bucketed AS (
                    SELECT
                        CASE
                            WHEN date_count <= ?
                                THEN chart_date
                            ELSE
                                min_date
                                + (
                                    FLOOR(
                                        EPOCH(chart_date - min_date)
                                        / GREATEST(
                                            1,
                                            CEIL(
                                                EPOCH(max_date - min_date)
                                                / ?
                                            )
                                        )
                                    )
                                    * GREATEST(
                                        1,
                                        CEIL(
                                            EPOCH(max_date - min_date)
                                            / ?
                                        )
                                    )
                                ) * INTERVAL '1 second'
                        END AS chart_date,
                        chart_value
                    FROM source
                    CROSS JOIN date_range
                )
                SELECT
                    chart_date AS {x},
                    AVG(chart_value) AS {y}
                FROM bucketed
                GROUP BY chart_date
                ORDER BY chart_date
            """

            return connection.execute(
                query,
                [
                    str(parquet_path),
                    MAX_CHART_POINTS,
                    MAX_CHART_POINTS,
                    MAX_CHART_POINTS,
                ],
            ).fetchdf()


        if chart_type == "bar":
            x = _quote_identifier(x_axis)
            y = _quote_identifier(y_axis)

            query = f"""
                SELECT
                    CAST({x} AS VARCHAR) AS {x},
                    AVG(TRY_CAST({y} AS DOUBLE)) AS {y}
                FROM read_parquet(?)
                WHERE
                    {x} IS NOT NULL
                    AND TRY_CAST({y} AS DOUBLE) IS NOT NULL
                GROUP BY 1
                ORDER BY 2 DESC
                LIMIT ?
            """

            return connection.execute(
                query,
                [str(parquet_path), MAX_CHART_POINTS],
            ).fetchdf()

        if chart_type == "histogram":
            x = _quote_identifier(x_axis)
            numeric = f"TRY_CAST({x} AS DOUBLE)"

            summary = connection.execute(
                f"""
                SELECT
                    COUNT({numeric}),
                    MIN({numeric}),
                    MAX({numeric})
                FROM read_parquet(?)
                """,
                [str(parquet_path)],
            ).fetchone()

            count, minimum, maximum = summary

            if not count:
                return pd.DataFrame(columns=["value", "frequency"])

            if minimum == maximum:
                return pd.DataFrame({
                    "value": [float(minimum)],
                    "frequency": [int(count)],
                })

            width = (maximum - minimum) / HISTOGRAM_BINS

            rows = connection.execute(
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
                GROUP BY 1
                ORDER BY 1
                """,
                [
                    minimum,
                    width,
                    HISTOGRAM_BINS - 1,
                    str(parquet_path),
                ],
            ).fetchall()

            frequencies = [0] * HISTOGRAM_BINS

            for bin_index, frequency in rows:
                frequencies[bin_index] = int(frequency)

            centers = [
                float(minimum + (index + 0.5) * width)
                for index in range(HISTOGRAM_BINS)
            ]

            return pd.DataFrame({
                "value": centers,
                "frequency": frequencies,
            })

        if chart_type == "scatter":
            x = _quote_identifier(x_axis)
            y = _quote_identifier(y_axis)

            query = f"""
                WITH valid_data AS (
                    SELECT
                        TRY_CAST({x} AS DOUBLE) AS {x},
                        TRY_CAST({y} AS DOUBLE) AS {y}
                    FROM read_parquet(?)
                    WHERE
                        TRY_CAST({x} AS DOUBLE) IS NOT NULL
                        AND TRY_CAST({y} AS DOUBLE) IS NOT NULL
                )
                SELECT *
                FROM valid_data
                USING SAMPLE {MAX_CHART_POINTS} ROWS
            """

            return connection.execute(
                query,
                [str(parquet_path)],
            ).fetchdf()

        if chart_type == "box":
            y = _quote_identifier(y_axis)

            query = f"""
                WITH valid_data AS (
                    SELECT TRY_CAST({y} AS DOUBLE) AS {y}
                    FROM read_parquet(?)
                    WHERE TRY_CAST({y} AS DOUBLE) IS NOT NULL
                )
                SELECT *
                FROM valid_data
                USING SAMPLE {MAX_CHART_POINTS} ROWS
            """

            return connection.execute(
                query,
                [str(parquet_path)],
            ).fetchdf()

        raise ValueError(f"Unsupported chart type: {chart_type}")

    finally:
        connection.close()


def _build_heatmap(
    parquet_path: Path,
    title: str,
    column_types: dict | None = None,
):
    """Build a correlation heatmap using cached classifications."""

    if column_types is None:
        column_types = classify_parquet_columns(parquet_path)

    numerical_columns = column_types.get("numerical", [])

    if len(numerical_columns) < 2:
        raise ValueError(
            "At least two numerical columns are required "
            "for a correlation heatmap."
        )

    correlations = analyze_parquet_correlations(
        parquet_path,
        numerical_columns,
    )

    matrix = correlations["pearson"]

    valid_columns = [
        column
        for column in numerical_columns
        if matrix[column].get(column) is not None
    ]

    if len(valid_columns) < 2:
        raise ValueError(
            "At least two varying numerical columns are required."
        )

    correlation_df = pd.DataFrame(
        [
            [matrix[row].get(column) for column in valid_columns]
            for row in valid_columns
        ],
        index=valid_columns,
        columns=valid_columns,
    )

    return px.imshow(
        correlation_df,
        text_auto=".2f",
        color_continuous_scale="RdBu_r",
        zmin=-1,
        zmax=1,
        title=title,
    )


def build_parquet_chart_config(
    parquet_path: str | Path,
    recommendation: dict,
    column_types: dict | None = None,
) -> dict:
    """Build a bounded Plotly chart from a Parquet dataset."""

    parquet_path = Path(parquet_path)

    if not parquet_path.exists():
        raise FileNotFoundError("Dataset Parquet file was not found.")

    chart_type = recommendation.get("chart_type")
    title = recommendation.get("title", "Data Visualization")
    x_axis = recommendation.get("x_axis")
    y_axis = recommendation.get("y_axis")

    if chart_type not in SUPPORTED_CHART_TYPES:
        raise ValueError(f"Unsupported chart type: {chart_type}")

    if chart_type == "heatmap":
        fig = _build_heatmap(
            parquet_path,
            title,
            column_types=column_types,
        )

    else:
        chart_df = _fetch_chart_data(
            parquet_path,
            recommendation,
        )

        if chart_df.empty:
            raise ValueError(
                "No valid data available to generate this chart."
            )

        if chart_type == "line":
            fig = px.line(
                chart_df,
                x=x_axis,
                y=y_axis,
                title=title,
                markers=True,
            )

        elif chart_type == "bar":
            fig = px.bar(
                chart_df,
                x=x_axis,
                y=y_axis,
                title=title,
                text_auto=".2s",
            )

        elif chart_type == "histogram":
            fig = px.bar(
                chart_df,
                x="value",
                y="frequency",
                title=title,
                labels={
                    "value": x_axis,
                    "frequency": "Frequency",
                },
            )

        elif chart_type == "scatter":
            fig = px.scatter(
                chart_df,
                x=x_axis,
                y=y_axis,
                title=title,
                opacity=0.7,
            )

        elif chart_type == "box":
            fig = px.box(
                chart_df,
                y=y_axis,
                title=title,
                points="outliers",
            )

    fig.update_layout(
        template="plotly_white",
        title_x=0.5,
        margin=dict(l=40, r=40, t=70, b=40),
        height=450,
    )

    chart_data = json.loads(fig.to_json())

    return {
        "chart_id": recommendation.get("chart_id"),
        "chart_type": chart_type,
        "title": title,
        "description": recommendation.get("description"),
        "reason": recommendation.get("reason"),
        "data": chart_data["data"],
        "layout": chart_data["layout"],
    }
