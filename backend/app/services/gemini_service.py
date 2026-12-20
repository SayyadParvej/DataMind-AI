import logging

from threading import BoundedSemaphore

from google import genai
from google.genai import types, errors

from app.core.config import settings


logger = logging.getLogger(__name__)


_gemini_semaphore = BoundedSemaphore(
    settings.gemini_max_concurrent_requests
)


class GeminiServiceError(Exception):
    """Raised when Gemini API communication fails."""


class GeminiCapacityError(GeminiServiceError):
    """Raised when all Gemini processing slots are busy."""


class GeminiTimeoutError(GeminiServiceError):
    """Raised when a Gemini request times out."""


def generate_text(
    prompt: str,
    *,
    timeout_seconds: int | None = None,
) -> str:
    """
    Generate text using Gemini with bounded concurrency,
    explicit timeout and sanitized error handling.
    """

    if not settings.gemini_api_key:
        raise GeminiServiceError(
            "The AI service is not configured."
        )

    if not isinstance(prompt, str) or not prompt.strip():
        raise GeminiServiceError(
            "The AI request contains no valid input."
        )

    if len(prompt) > settings.gemini_max_prompt_chars:
        raise GeminiServiceError(
            "The AI request exceeds the supported input size."
        )

    acquired = _gemini_semaphore.acquire(
        timeout=settings.gemini_slot_timeout_seconds
    )

    if not acquired:
        raise GeminiCapacityError(
            "The AI service is currently busy. "
            "Please retry shortly."
        )

    try:

        if timeout_seconds is None:
            timeout_seconds = settings.gemini_timeout_seconds

        http_options = types.HttpOptions(
            timeout=timeout_seconds * 1000,
            retry_options=types.HttpRetryOptions(
                attempts=1,
            ),
        )

        with genai.Client(
            api_key=settings.gemini_api_key,
            http_options=http_options,
        ) as client:

            response = client.models.generate_content(
                model=settings.gemini_model,
                contents=prompt,
            )

            result = response.text

            if not result or not result.strip():
                raise GeminiServiceError(
                    "The AI service returned an empty response. "
                    "Please try again."
                )

            return result.strip()

    except GeminiServiceError:
        raise

    except errors.APIError as exc:

        status_code = getattr(exc, "code", None)

        logger.warning(
            "Gemini provider error | status=%s",
            status_code,
        )

        if status_code in (401, 403):
            raise GeminiServiceError(
                "The AI service configuration "
                "requires attention."
            ) from None

        if status_code == 429:
            raise GeminiCapacityError(
                "The AI service usage limit has been reached. "
                "Please retry later."
            ) from None

        if status_code in (408, 504):
            raise GeminiTimeoutError(
                "The AI service took too long to respond. "
                "Please try again."
            ) from None

        if status_code in (500, 502, 503):
            raise GeminiServiceError(
                "The AI service is temporarily unavailable. "
                "Please try again later."
            ) from None

        raise GeminiServiceError(
            "The AI service could not process the request."
        ) from None

    except TimeoutError:

        logger.warning(
            "Gemini request timed out."
        )

        raise GeminiTimeoutError(
            "The AI service took too long to respond. "
            "Please try again."
        ) from None

    except Exception as exc:

        exception_name = type(exc).__name__

        logger.warning(
            "Gemini communication failure | type=%s",
            exception_name,
        )

        if "timeout" in exception_name.lower():
            raise GeminiTimeoutError(
                "The AI service took too long to respond. "
                "Please try again."
            ) from None

        raise GeminiServiceError(
            "Unable to communicate with the AI service. "
            "Please try again later."
        ) from None

    finally:
        _gemini_semaphore.release()