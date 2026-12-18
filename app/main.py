from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncIterator

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from app.infrastructure.adapters.persistence.brevecredito.models import Base
from app.infrastructure.adapters.persistence.brevecredito.payment_repository import (
    MariaDBPaymentRepository,
)
from app.infrastructure.adapters.persistence.igd.credit_repository import (
    MariaDBCreditRepository,
)
from app.infrastructure.config.settings import Settings
from app.infrastructure.logging_config import configure_logging
from app.infrastructure.web.api import build_api_router
from app.infrastructure.web.dependencies import ApplicationServices
from app.infrastructure.web.services import build_services

FRONTEND_DIR = Path(__file__).resolve().parents[1] / "frontend"


def create_app(
    settings: Settings | None = None,
    services: ApplicationServices | None = None,
) -> FastAPI:
    config = settings or Settings()
    configure_logging()
    engines = []

    if services is None:
        igd_engine = MariaDBCreditRepository.create_engine(config.igd_database_url)
        main_engine = MariaDBPaymentRepository.create_engine(config.brevecredito_database_url)
        engines = [igd_engine, main_engine]
        credit_repository = MariaDBCreditRepository(igd_engine)
        payment_repository = MariaDBPaymentRepository(main_engine)
        services = build_services(config, credit_repository, payment_repository)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        if engines:
            Base.metadata.create_all(engines[1])
        try:
            yield
        finally:
            for engine in engines:
                engine.dispose()

    application = FastAPI(
        title="API de pagos de credito",
        description=(
            "Consulta de cartera de solo lectura y flujo de pago de demostracion "
            "con Wompi Sandbox."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )
    application.state.services = services
    application.add_middleware(
        CORSMiddleware,
        allow_origins=config.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type", "X-Event-Checksum"],
    )

    @application.middleware("http")
    async def request_logging(request: Request, call_next):
        started = time.perf_counter()
        response = await call_next(request)
        logging.getLogger("app.http").info(
            "request_completed",
            extra={
                "method": request.method,
                "status_code": response.status_code,
                "duration_ms": round((time.perf_counter() - started) * 1000, 2),
            },
        )
        return response

    application.include_router(build_api_router(), prefix="/api/v1")

    @application.exception_handler(SQLAlchemyError)
    async def database_error_handler(_: Request, __: SQLAlchemyError) -> JSONResponse:
        logging.getLogger("app.database").error("database_operation_failed")
        return JSONResponse(
            status_code=503,
            content={"detail": "Servicio de base de datos no disponible"},
        )

    @application.get("/resultado", include_in_schema=False)
    async def payment_result_page() -> FileResponse:
        return FileResponse(FRONTEND_DIR / "index.html")

    application.mount("/demo", StaticFiles(directory=FRONTEND_DIR, html=True), name="demo")
    return application


app = create_app()
