from fastapi import HTTPException
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Scope, Receive, Send


MIB = 1024 * 1024

MAX_UPLOAD_REQUEST_BYTES = 502 * MIB
MAX_API_REQUEST_BYTES = 1 * MIB
MAX_AUTH_REQUEST_BYTES = 8 * 1024


class RequestBodyLimitMiddleware:
    """Limit incoming HTTP request bodies."""

    def __init__(self, app: ASGIApp):
        self.app = app

    @staticmethod
    def _get_limit(scope: Scope) -> int:

        path = scope.get("path", "").rstrip("/")
        method = scope.get("method", "").upper()

        if (
            method == "POST"
            and path == "/api/v1/datasets/upload"
        ):
            return MAX_UPLOAD_REQUEST_BYTES

        if path.startswith("/api/v1/auth/"):
            return MAX_AUTH_REQUEST_BYTES

        return MAX_API_REQUEST_BYTES

    @staticmethod
    def _error_response(
        status_code: int,
        code: str,
        message: str,
    ) -> JSONResponse:

        return JSONResponse(
            status_code=status_code,
            content={
                "success": False,
                "error": {
                    "code": code,
                    "message": message,
                    "retryable": False,
                },
            },
            headers={
                "Cache-Control": "no-store",
                "X-Content-Type-Options": "nosniff",
                "X-Frame-Options": "DENY",
                "Referrer-Policy": "no-referrer",
            },
        )

    async def __call__(
        self,
        scope: Scope,
        receive: Receive,
        send: Send,
    ):

        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        limit = self._get_limit(scope)

        content_lengths = [
            value
            for name, value in scope.get("headers", [])
            if name.lower() == b"content-length"
        ]

        # Reject ambiguous or malformed Content-Length headers.
        if content_lengths:

            try:
                if len(content_lengths) != 1:
                    raise ValueError

                raw_length = content_lengths[0]

                if (
                    not raw_length
                    or len(raw_length) > 20
                    or not raw_length.isdigit()
                ):
                    raise ValueError

                declared_length = int(raw_length)

            except (ValueError, OverflowError):

                response = self._error_response(
                    400,
                    "INVALID_CONTENT_LENGTH",
                    "Invalid request content length.",
                )

                await response(scope, receive, send)
                return

            if declared_length > limit:

                response = self._error_response(
                    413,
                    "REQUEST_BODY_TOO_LARGE",
                    "Request exceeds the allowed size limit.",
                )

                await response(scope, receive, send)
                return

        received_bytes = 0
        response_started = False

        async def limited_receive():

            nonlocal received_bytes

            message = await receive()

            if message["type"] == "http.request":

                received_bytes += len(
                    message.get("body", b"")
                )

                if received_bytes > limit:
                    raise HTTPException(
                        status_code=413,
                        detail=(
                            "Request exceeds the allowed "
                            "size limit."
                        ),
                    )

            return message

        async def tracked_send(message):

            nonlocal response_started

            if message["type"] == "http.response.start":
                response_started = True

            await send(message)

        try:
            await self.app(
                scope,
                limited_receive,
                tracked_send,
            )

        except HTTPException as exc:

            if exc.status_code != 413 or response_started:
                raise

            response = self._error_response(
                413,
                "REQUEST_BODY_TOO_LARGE",
                "Request exceeds the allowed size limit.",
            )

            await response(scope, receive, send)