import logging

from fastapi import FastAPI, Request

from starlette.exceptions import (
    HTTPException as StarletteHTTPException,
)

from starlette.responses import JSONResponse

from app.services.gemini_service import (
    GeminiServiceError,
    GeminiCapacityError,
    GeminiTimeoutError,
)


logger = logging.getLogger(__name__)


HTTP_ERROR_CODES = {
    400: "INVALID_REQUEST",
    401: "AUTHENTICATION_REQUIRED",
    403: "ACCESS_DENIED",
    404: "RESOURCE_NOT_FOUND",
    405: "METHOD_NOT_ALLOWED",
    409: "RESOURCE_CONFLICT",
    413: "REQUEST_BODY_TOO_LARGE",
    415: "UNSUPPORTED_MEDIA_TYPE",
    422: "VALIDATION_ERROR",
    429: "RATE_LIMIT_EXCEEDED",
    500: "INTERNAL_SERVER_ERROR",
    502: "UPSTREAM_SERVICE_ERROR",
    503: "SERVICE_UNAVAILABLE",
    504: "UPSTREAM_TIMEOUT",
    507: "STORAGE_CAPACITY_EXCEEDED",
}


def build_error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    retryable: bool = False,
    headers: dict | None = None,
) -> JSONResponse:

    request_id = getattr(
        request.state,
        "request_id",
        "unknown",
    )

    response_headers = dict(headers or {})

    response_headers.update({
        "Cache-Control": "no-store",
        "X-Request-ID": request_id,
        "X-Content-Type-Options": "nosniff",
        "X-Frame-Options": "DENY",
        "Referrer-Policy": "no-referrer",
    })

    return JSONResponse(
        status_code=status_code,
        content={
            "success": False,
            "error": {
                "code": code,
                "message": message,
                "retryable": retryable,
                "request_id": request_id,
            },

            # Preserve compatibility with existing frontend.
            "detail": message,
            "request_id": request_id,
        },
        headers=response_headers,
    )


async def http_exception_handler(
    request: Request,
    exc: StarletteHTTPException,
):

    status_code = exc.status_code

    if status_code >= 500:

        messages = {
            500: (
                "An unexpected server error occurred. "
                "Please try again later."
            ),
            502: (
                "An external service could not complete "
                "the request."
            ),
            503: (
                "The service is temporarily unavailable. "
                "Please retry shortly."
            ),
            504: (
                "An external service took too long "
                "to respond."
            ),
            507: (
                "Available storage capacity has been exceeded."
            ),
        }

        message = messages.get(
            status_code,
            "Unable to complete the request.",
        )

    elif isinstance(exc.detail, str):
        message = exc.detail[:500]

    else:
        message = "The request could not be completed."

    return build_error_response(
        request=request,
        status_code=status_code,
        code=HTTP_ERROR_CODES.get(
            status_code,
            "HTTP_ERROR",
        ),
        message=message,
        retryable=status_code in (
            429,
            502,
            503,
            504,
        ),
        headers=exc.headers,
    )


async def gemini_capacity_exception_handler(
    request: Request,
    exc: GeminiCapacityError,
):

    return build_error_response(
        request=request,
        status_code=503,
        code="GEMINI_CAPACITY_EXCEEDED",
        message=str(exc),
        retryable=True,
        headers={
            "Retry-After": "30",
        },
    )


async def gemini_timeout_exception_handler(
    request: Request,
    exc: GeminiTimeoutError,
):

    return build_error_response(
        request=request,
        status_code=504,
        code="GEMINI_REQUEST_TIMEOUT",
        message=str(exc),
        retryable=True,
    )


async def gemini_service_exception_handler(
    request: Request,
    exc: GeminiServiceError,
):

    return build_error_response(
        request=request,
        status_code=502,
        code="GEMINI_SERVICE_ERROR",
        message=str(exc),
        retryable=False,
    )


def register_error_handlers(app: FastAPI):

    app.add_exception_handler(
        StarletteHTTPException,
        http_exception_handler,
    )

    app.add_exception_handler(
        GeminiCapacityError,
        gemini_capacity_exception_handler,
    )

    app.add_exception_handler(
        GeminiTimeoutError,
        gemini_timeout_exception_handler,
    )

    app.add_exception_handler(
        GeminiServiceError,
        gemini_service_exception_handler,
    )