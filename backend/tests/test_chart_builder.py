import unittest

from pathlib import Path
from tempfile import TemporaryDirectory

import duckdb

from app.analytics.duckdb_column_detector import (
    classify_parquet_columns,
)

from app.visualization.duckdb_chart_selector import (
    generate_parquet_chart_recommendations,
)

from app.visualization.duckdb_chart_builder import (
    build_parquet_chart_config,
)


class ChartBuilderTests(unittest.TestCase):
    """Verify DuckDB-based chart recommendation and generation."""

    def test_all_recommended_charts(self):
        """Generate and validate every recommended chart."""

        with TemporaryDirectory() as temporary_directory:

            parquet_path = (
                Path(temporary_directory) / "sales.parquet"
            )

            # Create an isolated sample dataset.
            with duckdb.connect(":memory:") as connection:

                connection.sql(
                    """
                    SELECT *
                    FROM (
                        VALUES
                            ('Laptop', 50000, 12000),
                            ('Mobile', 30000, 7000),
                            ('Tablet', 20000, 3000),
                            ('Laptop', 70000, 18000),
                            ('Mobile', 40000, 9000),
                            ('Tablet', 25000, 4000)
                    ) AS sales(
                        Product,
                        Sales,
                        Profit
                    )
                    """
                ).write_parquet(str(parquet_path))

            self.assertTrue(
                parquet_path.is_file(),
                "Sample Parquet file was not created.",
            )

            # Classify dataset columns.
            column_types = classify_parquet_columns(
                parquet_path
            )

            self.assertTrue(
                column_types,
                "Column classification returned no results.",
            )

            # Generate chart recommendations.
            recommendations = (
                generate_parquet_chart_recommendations(
                    parquet_path,
                    column_types=column_types,
                )
            )

            self.assertTrue(
                recommendations,
                "No chart recommendations generated.",
            )

            print(
                "\nTotal recommendations:",
                len(recommendations),
            )

            # Validate every recommendation.
            for recommendation in recommendations:

                with self.subTest(
                    chart_id=recommendation.get("chart_id")
                ):

                    chart = build_parquet_chart_config(
                        parquet_path,
                        recommendation,
                        column_types=column_types,
                    )

                    self.assertTrue(
                        chart["chart_id"],
                        "Chart ID is missing.",
                    )

                    self.assertTrue(
                        chart["chart_type"],
                        "Chart type is missing.",
                    )

                    self.assertTrue(
                        chart["title"],
                        "Chart title is missing.",
                    )

                    self.assertTrue(
                        chart["data"],
                        "Chart contains no traces.",
                    )

                    print(
                        f"PASS - {chart['chart_type']} - "
                        f"{chart['title']}"
                    )


if __name__ == "__main__":
    unittest.main()