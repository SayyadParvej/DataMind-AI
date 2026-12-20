import time

from collections import deque
from threading import Lock

from fastapi import APIRouter, Request, Response, HTTPException
from pydantic import BaseModel, Field, ConfigDict

from app.core.config import settings

from app.core.security import (
    verify_workspace_password,
    create_access_token,
    verify_access_token,
    extract_bearer_token,
)


router = APIRouter(
    prefix="/api/v1/auth",
    tags=["Authentication"],
)


# Login rate limiting.
MAX_LOGIN_ATTEMPTS = 5
LOGIN_WINDOW_SECONDS = 60

_login_attempts = deque()
_login_lock = Lock()


class LoginRequest(BaseModel):
    """Workspace login credentials."""

    password: str = Field(
        min_length=1,
        max_length=256,
        repr=False,
    )

    model_config = ConfigDict(
        extra="forbid",
        hide_input_in_errors=True,
    )


def _remove_expired_attempts(now: float):
    """Remove attempts outside the rate-limit window."""

    while (
        _login_attempts
        and now - _login_attempts[0]
        >= LOGIN_WINDOW_SECONDS
    ):
        _login_attempts.popleft()


def _authenticate_password(password: str):
    """Verify credentials with synchronized rate limiting."""

    with _login_lock:
        now = time.monotonic()

        _remove_expired_attempts(now)

        if len(_login_attempts) >= MAX_LOGIN_ATTEMPTS:
            retry_after = max(
                1,
                int(
                    LOGIN_WINDOW_SECONDS
                    - (now - _login_attempts[0])
                ) + 1,
            )

            raise HTTPException(
                status_code=429,
                detail=(
                    "Too many login attempts. "
                    "Please try again later."
                ),
                headers={
                    "Retry-After": str(retry_after),
                },
            )

        if not verify_workspace_password(password):
            _login_attempts.append(now)

            raise HTTPException(
                status_code=401,
                detail="Invalid workspace password.",
            )

        # Reset failed attempts after successful login.
        _login_attempts.clear()


def _disable_response_caching(response: Response):
    """Prevent authentication responses from being cached."""

    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"


@router.get("/status")
def authentication_status(response: Response):
    """Tell the frontend whether authentication is required."""

    _disable_response_caching(response)

    return {
        "success": True,
        "auth_enabled": settings.auth_enabled,
    }


@router.post("/login")
def login(
    payload: LoginRequest,
    response: Response,
):
    """Authenticate the workspace and issue an access token."""

    _disable_response_caching(response)

    if not settings.auth_enabled:
        raise HTTPException(
            status_code=400,
            detail="Workspace authentication is disabled.",
        )

    _authenticate_password(payload.password)

    token_data = create_access_token()

    return {
        "success": True,
        **token_data,
    }


@router.get("/session")
def validate_session(
    request: Request,
    response: Response,
):
    """Validate the current workspace session."""

    _disable_response_caching(response)

    if not settings.auth_enabled:
        return {
            "success": True,
            "auth_enabled": False,
            "authenticated": True,
        }

    token = extract_bearer_token(
        request.headers.get("Authorization")
    )

    if not token or not verify_access_token(token):
        raise HTTPException(
            status_code=401,
            detail="Your session is invalid or has expired.",
            headers={
                "WWW-Authenticate": "Bearer",
            },
        )

    return {
        "success": True,
        "auth_enabled": True,
        "authenticated": True,
    }