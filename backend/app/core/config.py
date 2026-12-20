import re

from pathlib import Path
from urllib.parse import urlsplit

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


BACKEND_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    """Application settings loaded from backend/.env."""

    # Application environment
    app_env: str = "development"

    # Frontend CORS origins
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173"
        ]
    )

    # Workspace authentication
    # Workspace storage limits.
    duckdb_max_temp_directory_size: str = Field(
        default="1GB",
        pattern=r"^[1-9][0-9]*(MB|GB)$",
    )

    max_storage_mb: int = Field(
        default=10240,
        ge=64,
    )

    min_free_disk_mb: int = Field(
        default=2048,
        ge=64,
    )

    auth_enabled: bool = False

    workspace_password: str | None = Field(
        default=None,
        repr=False,
    )

    auth_secret_key: str | None = Field(
        default=None,
        repr=False,
    )

    auth_token_expiry_hours: int = Field(
        default=8,
        ge=1,
        le=24,
    )

    # Gemini configuration
    gemini_api_key: str | None = Field(
        default=None,
        repr=False,
    )

    gemini_model: str = "gemini-3.1-flash-lite"

    gemini_timeout_seconds: int = Field(
        default=60,
        ge=10,
        le=120,
    )

    # Only the direct Insights endpoint uses this Gemini timeout.
    gemini_insights_timeout_seconds: int = Field(
        default=120,
        ge=10,
        le=120,
    )

    gemini_max_concurrent_requests: int = Field(
        default=2,
        ge=1,
        le=8,
    )

    gemini_slot_timeout_seconds: int = Field(
        default=5,
        ge=1,
        le=30,
    )

    gemini_max_prompt_chars: int = Field(
        default=250_000,
        ge=1000,
        le=1_000_000,
    )

    # DuckDB resource management
    duckdb_memory_limit: str = "2GB"

    duckdb_threads: int = Field(
        default=4,
        ge=1,
    )

    duckdb_max_concurrent_queries: int = Field(
        default=2,
        ge=1,
    )

    # Upload resource management
    max_concurrent_uploads: int = Field(
        default=2,
        ge=1,
    )

    # Dataset limits
    max_csv_rows: int = Field(
        default=5_000_000,
        ge=1,
    )

    max_dataset_columns: int = Field(
        default=200,
        ge=1,
    )

    # Chart generation
    max_chart_points: int = Field(
        default=5_000,
        ge=1,
    )

    max_chart_recommendations: int = Field(
        default=12,
        ge=1,
    )

    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        hide_input_in_errors=True,
    )

    @model_validator(mode="after")
    def validate_application_settings(self):
        # Validate application environment.
        self.app_env = self.app_env.strip().lower()

        if self.app_env not in {
            "development",
            "production",
        }:
            raise ValueError(
                "APP_ENV must be development or production."
            )

        # Normalize and validate CORS origins.
        normalized_origins = []

        for origin in self.cors_origins:
            origin = origin.strip().rstrip("/")

            if not origin:
                continue

            if "*" in origin:
                raise ValueError(
                    "Wildcard CORS origins are not allowed."
                )

            if any(char.isspace() for char in origin):
                raise ValueError(
                    "CORS origins cannot contain whitespace."
                )

            parsed = urlsplit(origin)

            if (
                parsed.scheme not in {"http", "https"}
                or not parsed.hostname
                or parsed.username is not None
                or parsed.password is not None
                or parsed.path
                or parsed.query
                or parsed.fragment
                or "?" in origin
                or "#" in origin
            ):
                raise ValueError(
                    "CORS_ORIGINS must contain valid HTTP "
                    "or HTTPS origins without paths."
                )

            # Accessing port also validates its range.
            try:
                parsed.port
            except ValueError:
                raise ValueError(
                    "CORS origin contains an invalid port."
                ) from None

            if self.app_env == "production":
                if parsed.scheme != "https":
                    raise ValueError(
                        "Production CORS origins must use HTTPS."
                    )

                hostname = parsed.hostname.lower()

                if hostname == "your-frontend-domain.com":
                    raise ValueError(
                        "Replace the placeholder production CORS origin."
                    )

                if (
                    hostname in {
                        "localhost",
                        "127.0.0.1",
                        "0.0.0.0",
                        "::1",
                    }
                    or hostname.endswith(".localhost")
                ):
                    raise ValueError(
                        "Production CORS origins must use "
                        "a deployed frontend domain."
                    )

            if origin not in normalized_origins:
                normalized_origins.append(origin)

        if not normalized_origins:
            raise ValueError(
                "CORS_ORIGINS must contain at least one "
                "valid origin."
            )

        self.cors_origins = normalized_origins

        # Normalize Gemini configuration.
        if self.gemini_api_key:
            self.gemini_api_key = (
                self.gemini_api_key.strip() or None
            )

        self.gemini_model = self.gemini_model.strip()

        if not self.gemini_model:
            raise ValueError(
                "GEMINI_MODEL cannot be empty."
            )

        # Validate production credentials.
        if self.app_env == "production":
            placeholder_keys = {
                "your_gemini_api_key_here",
                "your_production_gemini_api_key",
                "your_api_key_here",
                "changeme",
                "replace_me",
            }

            if (
                not self.gemini_api_key
                or self.gemini_api_key.lower()
                in placeholder_keys
            ):
                raise ValueError(
                    "A configured GEMINI_API_KEY "
                    "is required in production."
                )

        # Validate DuckDB memory limit.
        self.duckdb_memory_limit = (
            self.duckdb_memory_limit.strip()
        )

        memory_match = re.fullmatch(
            r"(\d+(?:\.\d+)?)\s*(KB|MB|GB|TB|KiB|MiB|GiB|TiB)",
            self.duckdb_memory_limit,
            flags=re.IGNORECASE,
        )

        if (
            memory_match is None
            or float(memory_match.group(1)) <= 0
        ):
            raise ValueError(
                "DUCKDB_MEMORY_LIMIT must be a positive "
                "memory size, such as 512MB or 2GB."
            )

        # Validate workspace authentication.
        if self.app_env == "production":
            if not self.auth_enabled:
                raise ValueError(
                    "Authentication is mandatory in production."
                )

        if self.auth_enabled:
            if (
                not self.workspace_password
                or not 16 <= len(self.workspace_password) <= 256
                or not self.workspace_password.strip()
            ):
                raise ValueError(
                    "WORKSPACE_PASSWORD must contain "
                    "between 16 and 256 characters."
                )

            if (
                not self.auth_secret_key
                or len(self.auth_secret_key) < 64
                or not self.auth_secret_key.strip()
            ):
                raise ValueError(
                    "AUTH_SECRET_KEY must contain "
                    "at least 64 characters."
                )

            placeholder_credentials = {
                "replace_with_a_random_password",
                "replace_with_a_random_signing_key",
                "your_workspace_password_here",
                "your_auth_secret_key_here",
                "changeme",
                "replace_me",
            }

            if (
                self.workspace_password.strip().lower()
                in placeholder_credentials
            ):
                raise ValueError(
                    "Replace the placeholder WORKSPACE_PASSWORD."
                )

            if (
                self.auth_secret_key.strip().lower()
                in placeholder_credentials
            ):
                raise ValueError(
                    "Replace the placeholder AUTH_SECRET_KEY."
                )

            if self.workspace_password == self.auth_secret_key:
                raise ValueError(
                    "Password and signing key must be different."
                )

        return self


settings = Settings()