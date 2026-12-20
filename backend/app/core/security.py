import base64
import binascii
import hashlib
import hmac
import json
import secrets
import time

from app.core.config import settings


TOKEN_VERSION = "v1"
TOKEN_AUDIENCE = "datamind-workspace"


def _encode(value: bytes) -> str:
    """Encode bytes using URL-safe Base64."""

    return (
        base64.urlsafe_b64encode(value)
        .decode("ascii")
        .rstrip("=")
    )


def _decode(value: str) -> bytes:
    """Decode URL-safe Base64."""

    padding = "=" * (-len(value) % 4)

    return base64.b64decode(
        value + padding,
        altchars=b"-_",
        validate=True,
    )


def _sign(value: str) -> str:
    """Create an HMAC-SHA256 signature."""

    if not settings.auth_secret_key:
        raise RuntimeError(
            "Authentication signing key is unavailable."
        )

    signature = hmac.new(
        settings.auth_secret_key.encode("utf-8"),
        value.encode("utf-8"),
        hashlib.sha256,
    ).digest()

    return _encode(signature)


def verify_workspace_password(password: str) -> bool:
    """Compare the submitted workspace password."""

    if not settings.workspace_password:
        return False

    return secrets.compare_digest(
        password.encode("utf-8"),
        settings.workspace_password.encode("utf-8"),
    )


def create_access_token() -> dict:
    """Create a signed, expiring workspace token."""

    if not settings.auth_enabled:
        raise RuntimeError(
            "Workspace authentication is disabled."
        )

    issued_at = int(time.time())

    expires_in = (
        settings.auth_token_expiry_hours * 3600
    )

    payload = {
        "sub": "workspace",
        "aud": TOKEN_AUDIENCE,
        "iat": issued_at,
        "exp": issued_at + expires_in,
        "jti": secrets.token_hex(16),
    }

    encoded_payload = _encode(
        json.dumps(
            payload,
            separators=(",", ":"),
        ).encode("utf-8")
    )

    signing_input = (
        f"{TOKEN_VERSION}.{encoded_payload}"
    )

    signature = _sign(signing_input)

    token = f"{signing_input}.{signature}"

    return {
        "access_token": token,
        "token_type": "bearer",
        "expires_in": expires_in,
        "expires_at": payload["exp"],
    }


def verify_access_token(token: str) -> bool:
    """Validate token signature, audience and expiry."""

    if (
        not settings.auth_enabled
        or not settings.auth_secret_key
        or not isinstance(token, str)
        or not token
        or len(token) > 4096
    ):
        return False

    try:
        version, encoded_payload, signature = (
            token.split(".")
        )

        if version != TOKEN_VERSION:
            return False

        signing_input = (
            f"{version}.{encoded_payload}"
        )

        expected_signature = _sign(signing_input)

        if not hmac.compare_digest(
            signature.encode("ascii"),
            expected_signature.encode("ascii"),
        ):
            return False

        payload = json.loads(
            _decode(encoded_payload).decode("utf-8")
        )

        if not isinstance(payload, dict):
            return False

        if payload.get("sub") != "workspace":
            return False

        if payload.get("aud") != TOKEN_AUDIENCE:
            return False

        issued_at = payload.get("iat")
        expires_at = payload.get("exp")

        if (
            type(issued_at) is not int
            or type(expires_at) is not int
        ):
            return False

        now = int(time.time())

        if issued_at > now + 30:
            return False

        if expires_at <= now:
            return False

        if expires_at <= issued_at:
            return False

        if (
            expires_at - issued_at
            > settings.auth_token_expiry_hours * 3600
        ):
            return False

        return True

    except (
        ValueError,
        TypeError,
        UnicodeError,
        binascii.Error,
    ):
        return False


def extract_bearer_token(
    authorization: str | None,
) -> str | None:
    """Extract a token from the Authorization header."""

    if not authorization:
        return None

    parts = authorization.split()

    if len(parts) != 2:
        return None

    scheme, token = parts

    if scheme.lower() != "bearer":
        return None

    return token