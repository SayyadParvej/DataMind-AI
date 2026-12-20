"""Check that a named subtotal cannot stand in for a different group or overall amount."""
import unittest

from app.services.quality_guard import NumericClaimError, validate_insight_quality


class GroupEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.metrics = {
            "overall": {"total_sales": 3370, "total_profit": 366, "total_quantity": 61, "profit_margin": 10.860534},
            "sales_by_region": [
                {"group_name": "East", "total_sales": 1720.0, "total_quantity": 25.0},
                {"group_name": "West", "total_sales": 1650.0, "total_quantity": 36.0},
            ],
            "sales_by_product": [{"category": "Phone", "total_sales": 1170},
                                 {"category": "Laptop", "total_sales": 1110}],
            "profit_by_region": [{"category": "East", "total_profit": 190},
                                 {"category": "West", "total_profit": 176}],
            "profit_margin_by_region": [{"category": "East", "profit_margin_percentage": 11.04651}],
        }

    def check(self, text):
        doc = {"key_insights": [{}, {}, {"observation": text}]}
        validate_insight_quality(doc, {"business_metrics": self.metrics})

    def reject(self, *claims):
        for text in claims:
            with self.subTest(text=text), self.assertRaises(NumericClaimError):
                self.check(text)

    def test_duckdb_group_name_and_quantity(self):
        self.check("East recorded total sales of 1720.0. West recorded total sales of 1650.0.")
        self.check("East recorded total quantity of 25.")
        self.check("Total quantity for West was 36.")
        self.check("Total quantity was 61.")
        self.reject("Total sales were 1720.", "West recorded total sales of 1720.",
                    "East recorded total sales of 25.", "East recorded total quantity of 1720.",
                    "West recorded total quantity of 25.", "Total quantity was 36.")
        self.metrics["sales_by_product"] = [
            {"group_name": "Laptop", "total_sales": 1110.0, "total_quantity": 21.0}
        ]
        self.check("Laptop recorded total sales of 1110.")
        self.reject("Laptop recorded total sales of 21.")

    def test_subject(self):
        for text in ("East recorded total sales of 1720.0.",
                     "The East region reported total sales of 1,720.",
                     "East, with total sales of 1720.0, led the regions.",
                     "East led with total sales of 1,720.00.",
                     "In East, total sales were 1720.", "East's total sales were 1720."):
            with self.subTest(text=text):
                self.check(text)

    def test_qualifier(self):
        self.check("Total sales were 1720 for East.")
        self.check("Total sales for the East region were 1,720.")
        self.reject("Total sales for West were 1,720.", "Total sales in West: 1720.")
        self.reject("The North region reported total sales of 3370.")
        self.check("Total sales were 1650 in the West region.")
        self.reject("Total sales were 1720 for West.", "Total sales were 1650 in East.",
                    "Total sales were 1720 for North.")

    def test_unqualified_and_overall(self):
        self.check("Total sales were 3370. East recorded total sales of 1720.")
        self.reject("Total sales were 1720.0.", "Overall total sales were 1,720.",
                    "East led the regions. Total sales were 1720.",
                    "East recorded overall total sales of 1720.")

    def test_two_names(self):
        self.check("East recorded total sales of 1720 and West recorded total sales of 1650.")
        self.reject("East recorded total sales of 1650 and West recorded total sales of 1720.",
                    "East recorded total sales of 1720 for West.")

    def test_products(self):
        self.check("Phone recorded total sales of 1170.")
        self.reject("Laptop recorded total sales of 1170.", "Phone recorded total sales of 1720.")

    def test_wrong_metric(self):
        self.check("East recorded total profit of 190.")
        self.reject("East recorded total profit of 1720.", "East recorded total sales of 190.",
                    "East recorded total sales of 3370.", "East recorded total sales of 1721.")

    def test_margin_and_sign(self):
        self.check("East reported a profit margin of 11.05%.")
        self.reject("East recorded profit margin of 10.86%.", "East recorded total sales of -1720.",
                    "East recorded total sales of 1720%.")

    def test_missing_and_ambiguous(self):
        self.metrics["sales_by_product"].append({"category": "East", "total_sales": 1110})
        self.reject("East reported total sales of 1720.")
        self.metrics.pop("sales_by_product")
        self.metrics.pop("sales_by_region")
        self.reject("East reported total sales of 1720.", "Total sales were 3370 for East.")

    def test_mapping_and_multiword_names(self):
        self.metrics["sales_by_region"] = {"North East": 1111, "West": 2259}
        self.check("NORTH EAST recorded total sales of 1,111.")
        self.reject("West recorded total sales of 1111.")
