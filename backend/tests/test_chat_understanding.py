"""Verify chat intent recognition and ranking limits."""

import unittest

from app.services.chat_understanding import (
    understand_question,
    QuestionUnderstandingError,
)


COLUMNS = [
    "Order Date",
    "Product",
    "Region",
    "Sales",
    "Profit",
    "Quantity",
]

COLUMN_TYPES = {
    "numerical": ["Sales", "Profit", "Quantity"],
    "categorical": ["Product", "Region"],
    "datetime": ["Order Date"],
}


class ChatUnderstanding(unittest.TestCase):
    def test_intents(self):
        cases = [
            ("What are the total sales?", "sum"),
            ("What is the average profit?", "average"),
            ("What is the median sales?", "median"),
            ("What is the maximum profit?", "maximum"),
            ("What is the minimum quantity?", "minimum"),
            ("Top 5 profitable products", "top_n"),
            ("Bottom 3 products by sales", "bottom_n"),
            ("Compare sales by region", "group_by"),
            ("Show monthly sales trends", "trend"),
            ("Show yearly profit trend", "trend"),
            ("Show missing values", "missing_values"),
            ("Find duplicate rows", "duplicates"),
            ("Show correlation", "correlation"),
            ("Summarize the dataset", "summary"),
            ("How many rows are there?", "row_count"),
            ("What happened over the previous quarter?", "unsupported"),
        ]
        for question, expected in cases:
            with self.subTest(question=question):
                result = understand_question(question, COLUMNS, COLUMN_TYPES, 1000)
                self.assertEqual(result["intent"], expected)

    def test_invalid_questions(self):
        for question in ("Top 21 products by sales", "Top 5 products"):
            with self.subTest(question=question):
                with self.assertRaises(QuestionUnderstandingError):
                    understand_question(question, COLUMNS, COLUMN_TYPES, 1000)

    def test_maximum_ranking_limit(self):
        result = understand_question(
            "Top 20 products by sales", COLUMNS, COLUMN_TYPES, 1000
        )
        self.assertEqual(result["top_n"], 20)


if __name__ == "__main__":
    unittest.main()
