"""Exercise chat calculations against a temporary Parquet dataset."""

import tempfile
import unittest
from pathlib import Path

import duckdb

from app.services.chat_analytics import ChatAnalyticsError, calculate_chat_answer


TEST_CASES = [
    ("What are the total sales?", "sum"),
    ("What is the average profit?", "average"),
    ("Top 5 profitable products", "top_n"),
    ("Compare sales by region", "group_by"),
    ("Show monthly sales trends", "trend"),
    ("Show correlation", "correlation"),
    ("Show missing values", "missing_values"),
    ("Find duplicate rows", "duplicates"),
    ("Summarize the dataset", "summary"),
]


class ChatIntegration(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.dataset = Path(directory.name) / "sales.parquet"

        # Two observations per day across a full year, with repeating categories.
        connection = duckdb.connect(":memory:")
        try:
            connection.execute(
                """
                COPY (
                    SELECT
                        CAST(DATE '2024-01-01' + CAST(i % 365 AS INTEGER)
                             AS TIMESTAMP) AS "Date",
                        CAST(100 + (i % 200) * 1.25 + (i % 5) AS DOUBLE) AS Sales,
                        CAST(20 + (i % 100) * 0.15 AS DOUBLE) AS Profit,
                        CAST(1 + i % 20 AS INTEGER) AS Quantity,
                        CASE i % 3 WHEN 0 THEN 'Laptop'
                             WHEN 1 THEN 'Mobile' ELSE 'Tablet' END AS Product,
                        CASE i % 4 WHEN 0 THEN 'North' WHEN 1 THEN 'South'
                             WHEN 2 THEN 'East' ELSE 'West' END AS Region
                    FROM range(730) AS rows_data(i)
                ) TO ? (FORMAT PARQUET)
                """,
                [str(cls.dataset)],
            )
        finally:
            connection.close()

    def test_supported_questions(self):
        for question, expected in TEST_CASES:
            with self.subTest(question=question):
                result = calculate_chat_answer(question, self.dataset)
                self.assertEqual(result["intent"], expected)
                self.assertIsInstance(result["data"], dict)
                self.assertTrue(result["data"])
                self.assertTrue(result["answer"])

    def test_reject_oversized_ranking(self):
        with self.assertRaises(ChatAnalyticsError):
            calculate_chat_answer("Top 21 products by sales", self.dataset)

    def test_reject_unsupported_question(self):
        with self.assertRaises(ChatAnalyticsError):
            calculate_chat_answer(
                "What happened over the previous quarter?", self.dataset
            )


if __name__ == "__main__":
    unittest.main()
