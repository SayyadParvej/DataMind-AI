
import json

from app.services.gemini_service import (
    generate_text,
    GeminiServiceError,
)

from app.services.quality_guard import validate_insight_quality

class InsightGenerationError(Exception):
    """Raised when AI insight generation fails."""


def build_analysis_summary(analysis: dict) -> dict:
    """
    Prepare a compact analytical summary for Gemini.

    Raw dataset records are never sent to Gemini.
    Calculated business metrics are included when available.

    Supports both DuckDB list-based categorical distributions
    and legacy dictionary-based categorical distributions.
    """

    statistics = analysis.get("statistics", {})

    numerical_statistics = {}

    for column, values in list(statistics.items())[:12]:
        numerical_statistics[column] = {
            "mean": values.get("mean"),
            "median": values.get("median"),
            "minimum": values.get("minimum"),
            "maximum": values.get("maximum"),
            "std_dev": values.get("std_dev"),
            "skewness": values.get("skewness"),
        }

    correlations = analysis.get("correlations", {})

    strong_relationships = correlations.get(
        "strong_relationships", []
    )[:10]

    distributions = analysis.get("distributions", {})

    categorical_distributions = distributions.get(
        "categorical", {}
    )

    categorical_summary = {}

    for column, values in list(
        categorical_distributions.items()
    )[:10]:

        # Current DuckDB distribution format.
        if isinstance(values, list):
            categories = values

        # Legacy dictionary-based distribution format.
        elif isinstance(values, dict):
            categories = values.get("top_categories", [])

        else:
            categories = []

        if not isinstance(categories, list):
            categories = []

        categorical_summary[column] = [
            category
            for category in categories
            if isinstance(category, dict)
        ][:5]

    outliers = analysis.get("outliers", {})

    outlier_summary = {
        column: {
            "outlier_count": values.get("outlier_count"),
            "outlier_percentage": values.get("outlier_percentage"),
        }
        for column, values in outliers.items()
        if values.get("outlier_count", 0) > 0
    }

    business_metrics = analysis.get("business_metrics", {})

    return {
        "dataset_summary": analysis.get("dataset_summary", {}),
        "column_types": analysis.get("column_types", {}),
        "numerical_statistics": numerical_statistics,
        "categorical_distributions": categorical_summary,
        "strong_relationships": strong_relationships,
        "outliers": outlier_summary,
        "datetime_analysis": analysis.get("datetime_analysis", {}),
        "business_metrics": business_metrics,
        "existing_findings": analysis.get("findings", [])[:15],
    }


def _build_prompt(summary: dict) -> str:
    """
    Build an evidence-based prompt for Gemini.
    """

    analytical_data = json.dumps(
        summary,
        indent=2,
        ensure_ascii=False,
        default=str,
    )

    return f"""
You are a senior business data analyst working inside DataMind AI.

Your task is to interpret analytical results and produce
accurate, practical business insights and recommendations.

Python has already calculated the supplied statistical and
business metrics. Your job is to interpret those results,
not invent or independently estimate numbers.

ANALYTICAL DATA:
{analytical_data}


==================================================
CRITICAL ANALYTICAL RULES
==================================================

1. FACTUAL ACCURACY

- Use only the supplied analytical results.
- Never invent statistics, values, percentages, trends, or relationships.
- Do not calculate unsupported metrics.
- Do not assume the currency or measurement unit.
- If information is unavailable, explicitly acknowledge it.

2. USE CALCULATED BUSINESS METRICS

When business_metrics are available:

- Use overall.total_sales for total sales.
- Use overall.total_profit for total profit.
- Use overall.total_quantity for total quantity.
- Use overall.profit_margin for overall margin in percentage points.
- Use sales_by_product for product sales comparisons.
- Use sales_by_region for regional sales comparisons.
- Use profit_by_product for product profit comparisons.
- Use profit_by_region for regional profit comparisons.
- Use profit_margin_by_product for product margin comparisons.
- Use profit_margin_by_region for regional margin comparisons.
- Use sales_trend for date-based sales observations.

These metrics are calculated by Python.

Do not contradict or replace the supplied calculated values.

3. PROFIT MARGIN INTERPRETATION

- Profit margin is calculated as total profit divided by total sales,
  multiplied by 100.
- Group-level margins use aggregated profit and aggregated sales.
- Do not describe aggregated margins as average transaction margins.
- A higher profit margin does not automatically mean higher total profit.
- Distinguish profitability from sales volume and total profit.

4. CORRELATION IS NOT CAUSATION

- Correlation describes statistical association only.
- A strong correlation does not prove that one variable causes
  changes in another.
- Never infer consistent margins, stable pricing, or predictable
  profitability from a Sales-Profit correlation alone.
- Do not describe correlated variables as having a causal
  or operational relationship without supporting evidence.
- Use calculated margin metrics when discussing margin performance.
- If necessary calculations are unavailable, recommend further
  analysis instead of making a conclusion.

5. COUNTS VS FINANCIAL VALUES

- Category percentages from categorical distributions represent
  record or transaction shares.
- Do not describe them as revenue share or profit share.
- Use sales_by_product or sales_by_region for actual sales totals.
- Use profit_by_product or profit_by_region for actual profit totals.
- Never confuse record counts, sales totals, and profit totals.

6. OBSERVATIONS VS BUSINESS INTERPRETATIONS

For each key insight:

- observation must describe what the data actually demonstrates.
- business_impact should explain why the observation may matter.
- Clearly distinguish verified facts from possible explanations.
- Use cautious language when discussing implications.
- Never present a hypothesis as an established fact.

STRICTLY AVOID THESE UNSUPPORTED CONCLUSIONS:

- Do not claim that lower margins are caused by higher costs.
- Do not claim pricing power or pricing problems without pricing data.
- Do not claim regional operational inefficiency without cost or
  operational metrics.
- Do not describe sales variation as unstable demand without
  supporting demand or order-frequency evidence.
- Do not claim inventory problems without inventory data.

If a possible explanation is worth investigating, explicitly
label it as a hypothesis that requires additional data.

7. TIME-BASED ANALYSIS

- Use sales_trend when available.
- Describe changes only when supported by supplied dates and values.
- A short observation period does not establish seasonal patterns.
- Do not forecast future sales from a small dataset.
- Acknowledge limited time coverage where relevant.
- Daily variation alone does not prove unstable demand.

8. SAMPLE SIZE AND DATA QUALITY

- Consider dataset row count and date coverage.
- Do not make long-term conclusions from a small sample.
- Do not claim statistical significance unless established.
- Do not claim a dataset is completely reliable merely because
  missing values and duplicates are absent.
- Report only quality issues supported by the supplied analysis.

9. RECOMMENDATIONS AND SUGGESTED ACTIONS

Every recommendation MUST contain four fields:

- priority: high, medium, or low.
- action: a concise recommendation title describing what should
  be investigated or improved.
- reason: the specific analytical evidence supporting the
  recommendation.
- suggested_action: a separate, concrete next step explaining
  exactly what a business user or analyst should do.

IMPORTANT DISTINCTION:

- action explains WHAT should be done.
- reason explains WHY it is recommended.
- suggested_action explains HOW to start doing it.

Example:

{{
    "priority": "medium",
    "action": "Investigate the lower Tablet profit margin.",
    "reason": "The product margin is below the overall margin.",
    "suggested_action": "Review Tablet-level purchase costs, discounts,
    and selling prices to identify the factors contributing to
    the lower margin."
}}

Additional rules:

- suggested_action must be practical and specific.
- Do not simply repeat the action or reason.
- Do not invent information about the business.
- If additional information is needed, recommend collecting
  or reviewing that information.
- Do not claim an investigation has already been completed.
- Recommendations must address actual observations or limitations.
- Do not recommend major business decisions based on weak evidence.
- Use high priority only when evidence supports an urgent concern.
- Use medium or low priority for exploratory actions.
- Avoid duplicate recommendations.
- Return at least one meaningful suggested action for every
  recommendation.

10. LANGUAGE

- Use concise, professional business language.
- Avoid exaggerated or promotional claims.
- Avoid generic insights that could apply to any dataset.
- Every insight must be traceable to supplied analytical results.


==================================================
REQUIRED OUTPUT
==================================================

Return ONLY valid JSON using exactly this structure:

{{
    "executive_summary": "A concise, evidence-based overview.",

    "key_insights": [
        {{
            "title": "A short insight title",
            "observation": "A factual statement supported by the analysis.",
            "business_impact": "A cautious explanation of why it matters."
        }}
    ],

    "recommendations": [
        {{
            "priority": "high, medium, or low",
            "action": "A specific recommendation.",
            "reason": "The evidence supporting this recommendation.",
            "suggested_action": "A separate, concrete next step."
        }}
    ],

    "data_quality_notes": [
        "A data quality observation or analytical limitation."
    ]
}}

OUTPUT LIMITS:

- Maximum 5 key insights.
- Maximum 5 recommendations.
- Keep the executive summary concise.
- Return empty arrays when no meaningful findings exist.
- Every recommendation must include all four required fields.
- Every suggested_action must be a non-empty string.
- Do not include Markdown code fences.
- Do not include explanations outside the JSON.
"""


def _validate_insights(insights: dict) -> dict:
    """
    Validate Gemini's response structure and content.
    """

    if not isinstance(insights, dict):
        raise ValueError("Gemini returned an invalid JSON structure.")

    required_keys = [
        "executive_summary",
        "key_insights",
        "recommendations",
        "data_quality_notes",
    ]

    for key in required_keys:
        if key not in insights:
            raise ValueError(f"Missing required field: {key}")

    if not isinstance(insights["executive_summary"], str):
        raise ValueError("executive_summary must be a string.")

    if not insights["executive_summary"].strip():
        raise ValueError("executive_summary cannot be empty.")

    if not isinstance(insights["key_insights"], list):
        raise ValueError("key_insights must be a list.")

    if not isinstance(insights["recommendations"], list):
        raise ValueError("recommendations must be a list.")

    if not isinstance(insights["data_quality_notes"], list):
        raise ValueError("data_quality_notes must be a list.")

    if len(insights["key_insights"]) > 5:
        raise ValueError("Gemini returned more than 5 key insights.")

    if len(insights["recommendations"]) > 5:
        raise ValueError("Gemini returned more than 5 recommendations.")

    insight_fields = [
        "title",
        "observation",
        "business_impact",
    ]

    for index, item in enumerate(insights["key_insights"]):

        if not isinstance(item, dict):
            raise ValueError(
                f"Key insight {index + 1} must be an object."
            )

        for field in insight_fields:

            if (
                not isinstance(item.get(field), str)
                or not item[field].strip()
            ):
                raise ValueError(
                    f"Key insight {index + 1} has an invalid {field}."
                )

    recommendation_fields = [
        "priority",
        "action",
        "reason",
        "suggested_action",
    ]

    allowed_priorities = {"high", "medium", "low"}

    for index, item in enumerate(insights["recommendations"]):

        if not isinstance(item, dict):
            raise ValueError(
                f"Recommendation {index + 1} must be an object."
            )

        for field in recommendation_fields:

            if (
                not isinstance(item.get(field), str)
                or not item[field].strip()
            ):
                raise ValueError(
                    f"Recommendation {index + 1} has an invalid {field}."
                )

        item["priority"] = item["priority"].lower().strip()

        if item["priority"] not in allowed_priorities:
            raise ValueError(
                f"Recommendation {index + 1} has an invalid priority."
            )

    for index, note in enumerate(insights["data_quality_notes"]):

        if not isinstance(note, str) or not note.strip():
            raise ValueError(
                f"Data quality note {index + 1} must be a non-empty string."
            )

    return insights


def generate_dataset_insights(
    analysis: dict,
    *,
    timeout_seconds: int | None = None,
) -> dict:
    """
    Generate business insights using Gemini.
    """

    try:
        summary = build_analysis_summary(analysis)

        prompt = (
            "Use only figures supplied for the exact metric and group. "
            "Quote overall amounts and counts exactly. Use supplied percentage "
            "points rounded to two decimals. Avoid scaled amounts, numbered "
            "lists, illustrative numbers and new calculations. Omit unsupported "
            "figures. For totals use direct labels such as Total sales, Total "
            "profit, Total quantity or Overall profit margin. For any region or "
            "product subtotal use a separate sentence in this form, substituting "
            "the actual group_name, metric and amount: <name> recorded total sales of "
            "<amount>. Always include the group in the same sentence as the amount. "
            "Do not use a subtotal as a dataset total. Omit ambiguous amounts.\n\n"
            + _build_prompt(summary)
        )

        if timeout_seconds is None:
            response_text = generate_text(prompt)
        else:
            response_text = generate_text(prompt, timeout_seconds=timeout_seconds)

        cleaned_response = response_text.strip()

        # Remove Markdown code fences if Gemini adds them.
        if cleaned_response.startswith("```"):
            cleaned_response = cleaned_response.split("\n", 1)[-1]
            cleaned_response = cleaned_response.rsplit(
                "```", 1
            )[0].strip()

        insights = json.loads(cleaned_response)

        validated_insights = _validate_insights(insights)

        return validate_insight_quality(
                                            validated_insights,
                                            summary,
                                        )

    except GeminiServiceError:
        raise

    except (json.JSONDecodeError, ValueError, TypeError) as exc:
        raise InsightGenerationError(
            f"Unable to process Gemini's response: {str(exc)}"
        ) from exc

    except Exception as exc:
        raise InsightGenerationError(
            f"Insight generation failed: {str(exc)}"
        ) from exc
