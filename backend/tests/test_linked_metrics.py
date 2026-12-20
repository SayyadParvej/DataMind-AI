"""Regression tests for linked amounts in one insight observation."""
import unittest

from app.services.quality_guard import NumericClaimError, validate_insight_quality


class LinkedMetricTests(unittest.TestCase):
    def setUp(self):
        self.metrics = {
            "overall": {"total_sales": 3370, "total_profit": 366, "total_quantity": 61},
            "sales_by_region": [
                {"group_name": "West", "total_sales": 1650.0, "total_quantity": 36.0},
                {"group_name": "East", "total_sales": 1720.0, "total_quantity": 25.0},
            ],
            "sales_by_product": [
                {"group_name": "Laptop", "total_sales": 1110, "total_quantity": 21},
            ],
            "profit_by_region": [
                {"group_name": "West", "total_profit": 176.0},
                {"group_name": "East", "total_profit": 190.0},
            ],
        }
        self.west = "The West region recorded total sales of 1650.0"
        self.east = "The East region recorded total sales of 1720.0"

    def check(self, observation, **extra):
        doc = {"key_insights": [{}, {}, {"observation": observation, **extra}]}
        validate_insight_quality(doc, {"business_metrics": self.metrics})

    def test_linked_region_totals(self):
        self.check(self.west + " with a total quantity of 36.0. " +
                   self.east + " with a total quantity of 25.0.")
        self.check("West recorded total sales of 1,650.00, with a total quantity of 36.")

    def test_swapped_and_overall_quantities_fail(self):
        for qty in ("25.0", "61.0", "36.01", "-36.0", "36%", "1650.0"):
            with self.subTest(qty=qty):
                with self.assertRaises(NumericClaimError) as caught:
                    self.check(self.west + " with a total quantity of " + qty + ".")
                self.assertEqual(caught.exception.metric, "group_total_quantity")

    def test_new_subject_replaces_previous(self):
        phrase = self.west + " with a total quantity of 36.0, while " + self.east.lower()
        self.check(phrase + " and a total quantity of 25.")
        with self.assertRaises(NumericClaimError):
            self.check(phrase + " and a total quantity of 36.")

    def test_explicit_scope_and_boundaries(self):
        self.check(self.west + " and an overall total quantity of 61.")
        self.check(self.west + " and total quantity for East was 25.")
        self.check(self.west + " and a total quantity of 25 for East.")
        for sep in (". ", "; ", "\n", ". Across the dataset, "):
            with self.subTest(sep=sep):
                self.check(self.west + sep + "Total quantity was 61.")
                with self.assertRaises(NumericClaimError):
                    self.check(self.west + sep + "Total quantity was 36.")
        with self.assertRaises(NumericClaimError):
            self.check(self.west + " and overall total quantity of 36.")

    def test_no_cross_field_or_unrelated_number(self):
        self.check(self.west, business_impact="Total quantity was 61.")
        with self.assertRaises(NumericClaimError):
            self.check(self.west, business_impact="Total quantity was 36.")
        with self.assertRaises(NumericClaimError):
            self.check(self.west + " across 25 records, with a total quantity of 36.")

    def test_product_scope_and_missing_values(self):
        self.check("Laptop recorded total sales of 1110 and total quantity of 21.")
        with self.assertRaises(NumericClaimError):
            self.check("Laptop recorded total sales of 1110 and total quantity of 36.")
        del self.metrics["sales_by_region"][0]["total_quantity"]
        with self.assertRaises(NumericClaimError):
            self.check(self.west + " with a total quantity of 61.")

    def test_linked_profit_and_reversed_order(self):
        self.check(self.west + ", total profit of 176 and a total quantity of 36.")
        self.check("East recorded total quantity of 25 and total sales of 1720.")
        with self.assertRaises(NumericClaimError):
            self.check(self.west + ", total profit of 190 and a total quantity of 36.")
