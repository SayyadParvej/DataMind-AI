from app.core.error_handlers import register_error_handlers

from app.core.request_limits import RequestBodyLimitMiddleware

from app.services.storage_lifecycle import (
    initialize_storage_directories,
    cleanup_stale_temporary_files,
)

from app.services.storage_capacity import (
    StorageCapacityError,
)


import logging
import tempfile
import time

from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.core.logging_config import configure_logging
from app.core.auth_middleware import workspace_auth_middleware

from app.api.routes.auth import router as auth_router
from app.api.routes.upload import router as upload_router
from app.api.routes.analysis import router as analysis_router
from app.api.routes.visualization import router as visualization_router
from app.api.routes.insights import router as insights_router
from app.api.routes.chat import router as chat_router

from app.services.duckdb_manager import (
    DuckDBCapacityError,
    UploadCapacityError,
    duckdb_query_slot,
    get_duckdb_connection,
)

from app.services.dataset_store import DATASETS_DIR

from app.core.config import settings

from app.api.routes.quality import router as quality_router
from app.api.routes.cleaning import router as cleaning_router
from app.api.routes.transformations import router as transformations_router

from app.api.routes.reports import router as reports_router

logger = logging.getLogger("datamind.requests")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize application services during startup."""

    configure_logging()

    initialize_storage_directories()

    cleanup_summary = cleanup_stale_temporary_files()

    logger.info(
        "Storage cleanup completed | "
        "removed_files=%s | "
        "reclaimed_bytes=%s | "
        "failed_files=%s",
        cleanup_summary["removed_files"],
        cleanup_summary["reclaimed_bytes"],
        cleanup_summary["failed_files"],
    )

    logger.info("DataMind AI application started.")

    yield

    logger.info("DataMind AI application shutting down.")


app = FastAPI(
    title="DataMind AI",
    description="AI-Powered Automated Data Analyst",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.app_env == "development" else None,
    redoc_url="/redoc" if settings.app_env == "development" else None,
    openapi_url="/openapi.json" if settings.app_env == "development" else None,
)

# Centralized workspace authentication.
app.middleware("http")(workspace_auth_middleware)

# Incoming HTTP request size protection.
app.add_middleware(RequestBodyLimitMiddleware)

# CORS configuration.
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "Retry-After"],
)

# Request tracking and execution-time logging.
@app.middleware("http")
async def request_logging_middleware(
    request: Request,
    call_next,
):
    request_id = str(uuid4())
    request.state.request_id = request_id

    start_time = time.perf_counter()

    try:
        response = await call_next(request)

        duration_ms = (
            time.perf_counter() - start_time
        ) * 1000

        response.headers["X-Request-ID"] = request_id

        log_message = (
            "Request completed | request_id=%s | "
            "method=%s | path=%s | status=%s | "
            "duration_ms=%.2f"
        )

        log_args = (
            request_id,
            request.method,
            request.url.path,
            response.status_code,
            duration_ms,
        )

        if response.status_code >= 500:
            logger.error(log_message, *log_args)

        elif response.status_code >= 400:
            logger.warning(log_message, *log_args)

        else:
            logger.info(log_message, *log_args)

        return response

    except Exception:
        duration_ms = (
            time.perf_counter() - start_time
        ) * 1000

        logger.error(
            "Request interrupted | request_id=%s | "
            "method=%s | path=%s | duration_ms=%.2f",
            request_id,
            request.method,
            request.url.path,
            duration_ms,
        )

        raise


# Centralized DuckDB capacity handling.
@app.exception_handler(DuckDBCapacityError)
async def duckdb_capacity_exception_handler(
    request: Request,
    exc: DuckDBCapacityError,
):
    return JSONResponse(
        status_code=503,
        content={
            "success": False,
            "error": {
                "code": "DUCKDB_CAPACITY_EXCEEDED",
                "message": str(exc),
                "retryable": True,
            },
        },
        headers={"Retry-After": "5"},
    )


# Centralized upload capacity handling.
@app.exception_handler(UploadCapacityError)
async def upload_capacity_exception_handler(
    request: Request,
    exc: UploadCapacityError,
):
    return JSONResponse(
        status_code=503,
        content={
            "success": False,
            "error": {
                "code": "UPLOAD_CAPACITY_EXCEEDED",
                "message": str(exc),
                "retryable": True,
            },
        },
        headers={"Retry-After": "5"},
    )


# Sanitized request validation errors.
@app.exception_handler(RequestValidationError)
async def request_validation_exception_handler(
    request: Request,
    exc: RequestValidationError,
):
    request_id = getattr(
        request.state,
        "request_id",
        "unknown",
    )

    errors = [
        {
            "loc": error.get("loc", []),
            "msg": "Invalid input.",
            "type": error.get("type", "validation_error"),
        }
        for error in exc.errors()
    ]

    return JSONResponse(
        status_code=422,
        content={
            "success": False,
            "detail": errors,
            "request_id": request_id,
        },
        headers={
            "X-Request-ID": request_id,
            "Cache-Control": "no-store",
        },
    )


# Centralized unexpected error handling.
@app.exception_handler(Exception)
async def unexpected_exception_handler(
    request: Request,
    exc: Exception,
):
    request_id = getattr(
        request.state,
        "request_id",
        "unknown",
    )

    logger.error(
        "Unhandled application exception | "
        "request_id=%s | method=%s | path=%s",
        request_id,
        request.method,
        request.url.path,
        exc_info=(type(exc), exc, exc.__traceback__),
    )

    return JSONResponse(
        status_code=500,
        content={
            "success": False,
            "error": {
                "code": "INTERNAL_SERVER_ERROR",
                "message": (
                    "An unexpected server error occurred. "
                    "Please try again later."
                ),
                "retryable": False,
                "request_id": request_id,
            },
        },
        headers={"X-Request-ID": request_id},
    )


# Register API routes.
app.include_router(auth_router)
app.include_router(upload_router)
app.include_router(analysis_router)
app.include_router(visualization_router)
app.include_router(insights_router)
app.include_router(chat_router)
app.include_router(quality_router)
app.include_router(cleaning_router)
app.include_router(transformations_router)
app.include_router(reports_router)

# Liveness check.
@app.get("/health/live")
def liveness_check():
    """Confirm that the application process is running."""

    return {
        "status": "alive",
        "application": "DataMind AI",
    }


# Readiness check.
@app.get("/health")
def health_check():
    """Check API, DuckDB, and persistent storage availability."""

    checks = {
        "api": "healthy",
        "duckdb": "unavailable",
        "storage": "unavailable",
    }

    # Check DuckDB connectivity.
    try:
        with duckdb_query_slot(timeout=0.5):
            connection = get_duckdb_connection()

            try:
                result = connection.execute(
                    "SELECT 1"
                ).fetchone()

                if result == (1,):
                    checks["duckdb"] = "healthy"

            finally:
                connection.close()

    except DuckDBCapacityError:
        checks["duckdb"] = "busy"

    except Exception:
        logger.exception(
            "DuckDB health check failed."
        )

    # Check persistent storage read/write access.
    try:
        if not DATASETS_DIR.is_dir():
            raise OSError(
                "Dataset storage directory is unavailable."
            )

        with tempfile.NamedTemporaryFile(
            mode="wb",
            dir=DATASETS_DIR,
            prefix=".healthcheck_",
            delete=True,
        ) as probe_file:
            probe_file.write(b"datamind-health-check")
            probe_file.flush()

        checks["storage"] = "healthy"

    except Exception:
        logger.exception(
            "Dataset storage health check failed."
        )

    all_healthy = all(
        status == "healthy"
        for status in checks.values()
    )

    return JSONResponse(
        status_code=200 if all_healthy else 503,
        content={
            "status": (
                "healthy"
                if all_healthy
                else "degraded"
            ),
            "application": "DataMind AI",
            "checks": checks,
        },
    )


@app.get("/")
def home():
    return {
        "message": "Welcome to DataMind AI",
        "status": "Running",
    }


@app.exception_handler(StorageCapacityError)
async def storage_capacity_exception_handler(
    request: Request,
    exc: StorageCapacityError,
):
    return JSONResponse(
        status_code=507,
        content={
            "success": False,
            "error": {
                "code": "STORAGE_CAPACITY_EXCEEDED",
                "message": str(exc),
                "retryable": False,
            },
        },
        headers={
            "Cache-Control": "no-store",
        },
    )


# Register centralized HTTP and AI error handlers.
register_error_handlers(app)
