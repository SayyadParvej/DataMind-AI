
import json

from app.services.gemini_service import (
    generate_text,
    GeminiServiceError,
)


class ChatResponseError(Exception):
    """Raised when conversational answer generation fails."""


def generate_chat_response(
    question: str,
    calculation_result: dict,
) -> str:
    """
    Generate a natural-language explanation from verified
    Python calculation results.

    Raw dataset records are never sent to Gemini.
    """

    if not question or not question.strip():
        raise ChatResponseError("Question cannot be empty.")

    if not isinstance(calculation_result, dict):
        raise ChatResponseError("Invalid calculation result.")

    if not calculation_result.get("answer"):
        raise ChatResponseError("No calculation result is available.")

    # Only send the question and calculated analytical results.
    evidence = {
        "question": question.strip(),
        "calculated_result": calculation_result,
    }

    evidence_json = json.dumps(
        evidence,
        indent=2,
        ensure_ascii=False,
        default=str,
    )

    prompt = f"""
You are DataMind AI, a professional business data analyst.

Your task is to explain verified analytical results to a user
in clear, natural business language.

The calculations below were performed by Python.
You must explain the results, not perform new calculations.

VERIFIED ANALYTICAL RESULTS:

{evidence_json}


IMPORTANT RULES:

1. FACTUAL ACCURACY

- Use only the supplied calculated results.
- Never invent numbers, percentages, rankings, or statistics.
- Never estimate missing values.
- Do not introduce metrics that are not supplied.
- Do not contradict the calculated answer.

2. NUMERICAL ACCURACY

- Preserve the supplied numerical values.
- Do not independently calculate additional percentages,
  averages, totals, or ratios.
- If a value is unavailable, say so clearly.

3. BUSINESS INTERPRETATION

- Explain what the result means.
- Connect the result to the user's question.
- Distinguish factual observations from possible explanations.
- Do not claim that correlation proves causation.
- Do not assume the dataset represents the entire business.

4. DATA LIMITATIONS

- Mention relevant limitations when necessary.
- Do not claim that an analysis proves something
  that the supplied results cannot establish.

5. RESPONSE STYLE

- Use professional, concise business language.
- Answer the user's question directly.
- Use short paragraphs or bullet points when useful.
- Avoid unnecessary technical terminology.
- Do not repeat the entire calculation data.
- Do not mention internal implementation details.
- Do not use Markdown code fences.

Return only the natural-language answer.
Do not return JSON.
"""

    try:
        response = generate_text(prompt)

        if not isinstance(response, str) or not response.strip():
            raise ChatResponseError(
                "Gemini returned an empty explanation."
            )

        return response.strip()

    except GeminiServiceError:
        raise

    except ChatResponseError:
        raise

    except Exception as exc:
        raise ChatResponseError(
            f"Chat response generation failed: {str(exc)}"
        ) from exc
