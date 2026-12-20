from fastapi import Request
from fastapi.responses import JSONResponse

from app.core.config import settings

from app.core.security import (
    extract_bearer_token,
    verify_access_token,
)


PUBLIC_ENDPOINTS = frozenset({
    ("GET", "/"),
    ("GET", "/health"),
    ("GET", "/health/live"),
    ("GET", "/api/v1/auth/status"),
    ("POST", "/api/v1/auth/login"),
    ("GET", "/api/v1/auth/session"),
})

DEVELOPMENT_ENDPOINTS = frozenset({
    "/docs",
    "/docs/oauth2-redirect",
    "/redoc",
    "/openapi.json",
})


async def workspace_auth_middleware(
    request: Request,
    call_next,
):
    """Protect workspace endpoints from unauthorized access."""

    path = request.url.path.rstrip("/") or "/"
    method = request.method.upper()

    # Preserve browser CORS preflight requests.
    if method == "OPTIONS":
        return await call_next(request)

    is_public = (
        method,
        path,
    ) in PUBLIC_ENDPOINTS

    is_development_endpoint = (
        settings.app_env == "development"
        and method == "GET"
        and path in DEVELOPMENT_ENDPOINTS
    )

    if (
        settings.auth_enabled
        and not is_public
        and not is_development_endpoint
    ):
        token = extract_bearer_token(
            request.headers.get("Authorization")
        )

        if not token or not verify_access_token(token):
            return JSONResponse(
                status_code=401,
                content={
                    "success": False,
                    "error": {
                        "code": "AUTHENTICATION_REQUIRED",
                        "message": (
                            "Authentication is required "
                            "or your session has expired."
                        ),
                        "retryable": False,
                    },
                },
                headers={
                    "WWW-Authenticate": "Bearer",
                    "Cache-Control": "no-store",
                },
            )

    response = await call_next(request)

    # Prevent browsers and intermediaries from
    # caching sensitive workspace responses.
    if path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"

    # Basic HTTP response security.
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"

    return response