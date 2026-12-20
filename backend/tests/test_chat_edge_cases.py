"""Check missing values, grouping, and ranking in the DuckDB chat engine."""

import tempfile
import unittest
from pathlib import Path

import duckdb

from app.services.chat_analytics import ChatAnalyticsError, calculate_chat_answer


def create_test_dataset(parquet_path: Path):
    connection = duckdb.connect(":memory:")

    try:
        connection.execute("""
            CREATE TABLE test_data (
                Customer_ID VARCHAR,
                Product VARCHAR,
                Region VARCHAR,
                Sales DOUBLE,
                Profit DOUBLE
            )
        """)

        connection.execute("""
            INSERT INTO test_data VALUES
                ('C001', 'Laptop', 'North', 1000, 200),
                ('C002', 'Laptop', 'South', 2000, 400),
                ('C003', 'Mobile', 'North', 1500, 300),
                ('C004', 'Mobile', 'South', NULL, 100),
                ('C005', 'Tablet', 'North', 'NaN'::DOUBLE, 150),
                ('C006', 'Tablet', 'South', 500, 'NaN'::DOUBLE)
        """)

        connection.execute(
            "COPY test_data TO ? (FORMAT PARQUET)",
            [str(parquet_path)],
        )

    finally:
        connection.close()


class ChatEdgeCases(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.dataset = Path(directory.name) / "edge_cases.parquet"
        create_test_dataset(cls.dataset)

    def test_missing_counts(self):
        result = calculate_chat_answer("Show missing values", self.dataset)
        missing = result["data"]["columns"]
        self.assertEqual(missing["Sales"], 2)
        self.assertEqual(missing["Profit"], 1)

    def test_sales_excludes_null_and_nan(self):
        result = calculate_chat_answer("What are the total sales?", self.dataset)
        self.assertEqual(result["data"]["value"], 5000.0)
        self.assertEqual(result["data"]["valid_records"], 4)

    def test_average_profit_excludes_nan(self):
        result = calculate_chat_answer("What is the average profit?", self.dataset)
        self.assertAlmostEqual(result["data"]["value"], 230.0)
        self.assertEqual(result["data"]["valid_records"], 5)

    def test_group_by_region(self):
        result = calculate_chat_answer("Compare sales by region", self.dataset)
        self.assertTrue(result["data"]["comparison"])

    def test_reject_group_by_identifier(self):
        with self.assertRaises(ChatAnalyticsError):
            calculate_chat_answer("Compare sales by Customer ID", self.dataset)

    def test_product_ranking(self):
        result = calculate_chat_answer("Top 2 products by sales", self.dataset)
        self.assertEqual(result["data"]["rankings"][0]["category"], "Laptop")


if __name__ == "__main__":
    unittest.main()
