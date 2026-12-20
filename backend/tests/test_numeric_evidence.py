"""Numeric evidence regressions based on the 25-row sales fixture."""

from copy import deepcopy
import unittest

from app.services.quality_guard import NumericClaimError, validate_insight_quality


class NumericEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.summary = {
            "dataset_summary": {
                "total_rows": 25, "total_columns": 6,
                "duplicate_rows": 1, "missing_values": 0,
            },
            "business_metrics": {
                "overall": {
                    "total_sales": 3370.0, "total_profit": 366.0,
                    "total_quantity": 61.0, "profit_margin": 10.86053412462908,
                }
            },
        }

    def check_text(self, text):
        return validate_insight_quality({"executive_summary": text}, self.summary)

    def test_supported_formats(self):
        for value in ("3370", "3,370", "3370.00", "3,370.00"):
            for suffix in (".", " for the period."):
                with self.subTest(value=value, suffix=suffix):
                    self.check_text(f"Total sales were {value}{suffix}")

    def test_sales_cannot_use_profit_or_quantity(self):
        for claim in ("Total sales were 366.", "Total sales: 61",
                      "The total sales amounted to 366.", "Total sales were 366 for the period."):
            with self.subTest(claim=claim), self.assertRaises(NumericClaimError) as exc:
                self.check_text(claim)
            self.assertEqual(exc.exception.metric, "total_sales")

    def test_reversed_and_combined_totals(self):
        self.check_text("Total sales were 3,370 and total profit was 366.")
        for text in ("Total profit was 3370.", "Total quantity: 25",
                     "Total sales were 3,370, total profit was 61."):
            with self.subTest(text=text), self.assertRaises(NumericClaimError):
                self.check_text(text)

    def test_sign_and_percentage(self):
        for value in ("-3370", "\u22123,370", "3370%", "3370 percent"):
            with self.subTest(value=value), self.assertRaises(NumericClaimError):
                self.check_text(f"Total sales were {value}.")

    def test_scale_does_not_create_tolerance_for_totals(self):
        for value in ("3373", "3371", "3370.01", "9876543"):
            with self.subTest(value=value), self.assertRaises(NumericClaimError):
                self.check_text(f"Total sales were {value}.")

    def test_margin_rounding(self):
        self.check_text("The overall profit margin was 10.86%.")
        self.check_text("Overall margin: 10.861%")
        for value in ("25", "78.91", "10.85", "10.87"):
            with self.subTest(value=value), self.assertRaises(NumericClaimError):
                self.check_text(f"The overall profit margin was {value}%.")

    def test_count_is_exact(self):
        self.check_text("The dataset contains 25 rows.")
        self.check_text("Total columns: 6")
        for text in ("The dataset contains 6 rows.", "Row count: 61", "Total columns: 25"):
            with self.subTest(text=text), self.assertRaises(NumericClaimError):
                self.check_text(text)

    def test_observation_and_recommendation(self):
        for field in ("observation", "reason", "suggested_action"):
            doc = {"nested": [{field: "Total sales were 366."}]}
            with self.subTest(field=field), self.assertRaises(NumericClaimError):
                validate_insight_quality(doc, self.summary)

    def test_scoped_comparisons_are_not_overall_totals(self):
        self.summary["business_metrics"]["sales_by_region"] = {"East": 1250}
        self.check_text("Total sales were 1250 for East.")
        self.check_text("East total sales were 1250.")

    def test_explicit_metric_without_source(self):
        del self.summary["business_metrics"]["overall"]["total_sales"]
        with self.assertRaises(NumericClaimError):
            self.check_text("Total sales were 366.")
        with self.assertRaises(NumericClaimError):
            validate_insight_quality({"executive_summary": "There were 9 entries."}, {})

    def test_actual_losses_and_zero(self):
        values = self.summary["business_metrics"]["overall"]
        values["total_profit"] = -366.0
        self.check_text("Total profit was -366.")
        with self.assertRaises(NumericClaimError):
            self.check_text("Total profit was 366.")
        values["total_profit"] = 0
        self.check_text("Total profit was 0.")

    def test_general_and_nonnumeric_rules(self):
        with self.assertRaises(NumericClaimError):
            self.check_text("Unverified value 9876543.")
        with self.assertRaises(ValueError):
            self.check_text("Correlation proves causation.")
        with self.assertRaises(ValueError):
            self.check_text("Margins are stable.")
        self.check_text("Correlation does not prove causation.")

    def test_no_mutation(self):
        doc = {"key_insights": [{"observation": "Total sales: 3,370."}]}
        before = deepcopy((doc, self.summary))
        self.assertEqual(validate_insight_quality(doc, self.summary), doc)
        self.assertEqual(before, (doc, self.summary))

    def test_grouped_and_scaled_amounts(self):
        self.summary["business_metrics"]["sales_by_region"] = {"East": 1250}
        self.check_text("In East, total sales were 1250.")
        for text in ("Total sales: 33,70", "Total sales: 3370 million", "Total sales: 3370K"):
            with self.subTest(text=text), self.assertRaises(NumericClaimError):
                self.check_text(text)
        self.summary["business_metrics"]["overall"]["total_sales"] = 1234567
        self.check_text("Total sales were 12,34,567.")

    def test_diagnostic_is_separate_from_message(self):
        with self.assertRaises(NumericClaimError) as caught:
            self.check_text("Total sales: 9876543.")
        self.assertEqual(caught.exception.token, "9876543")
        self.assertEqual(caught.exception.metric, "total_sales")
        self.assertNotIn("9876543", str(caught.exception))

    def test_insight_service_rejects_swapped_totals(self):
        import json
        from unittest.mock import patch
        from app.services import insight_service as service
        payload = dict(executive_summary="Total sales were 366.", key_insights=[],
                       recommendations=[], data_quality_notes=[])
        with patch.object(service, "generate_text", return_value=json.dumps(payload)) as mock:
            with self.assertRaises(service.InsightGenerationError) as caught:
                service.generate_dataset_insights(self.summary)
        self.assertIsInstance(caught.exception.__cause__, NumericClaimError)
        mock.assert_called_once()
