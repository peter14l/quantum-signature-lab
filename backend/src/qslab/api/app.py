"""FastAPI application factory, CORS configuration, and structured error handlers."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from qslab.api import service
from qslab.api.routes import router
from qslab.quantum import QuantumError, ValidationError
from qslab.schemas.models import HealthResponse


def _error_response(
    *,
    status_code: int,
    code: str,
    message: str,
    details: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": details or {},
            }
        },
    )


def create_app() -> FastAPI:
    """Create and configure the Quantum Signature Lab FastAPI application."""
    app = FastAPI(
        title="Quantum Signature Lab API",
        version=service.SIMULATOR_VERSION,
        description=(
            "Research and educational simulation workbench for quantum digital-signature "
            "concepts. Empirical simulations are not formal security proofs."
        ),
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ],
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.exception_handler(service.NotFoundError)
    async def handle_not_found(_request: Request, exc: service.NotFoundError) -> JSONResponse:
        return _error_response(
            status_code=status.HTTP_404_NOT_FOUND,
            code="NOT_FOUND",
            message=str(exc),
        )

    @app.exception_handler(ValidationError)
    async def handle_domain_validation(_request: Request, exc: ValidationError) -> JSONResponse:
        return _error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="VALIDATION_ERROR",
            message=str(exc),
        )

    @app.exception_handler(QuantumError)
    async def handle_quantum_error(_request: Request, exc: QuantumError) -> JSONResponse:
        return _error_response(
            status_code=status.HTTP_400_BAD_REQUEST,
            code="SIMULATION_ERROR",
            message=str(exc),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return _error_response(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            code="REQUEST_VALIDATION_ERROR",
            message="Request payload failed schema validation.",
            details={"errors": exc.errors()},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_request: Request, exc: Exception) -> JSONResponse:
        return _error_response(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            code="INTERNAL_ERROR",
            message="An unexpected internal error occurred.",
            details={"type": type(exc).__name__},
        )

    @app.get("/health", response_model=HealthResponse)
    def health() -> HealthResponse:
        return service.get_health()

    app.include_router(router, prefix="/api/v1")
    return app


app = create_app()
