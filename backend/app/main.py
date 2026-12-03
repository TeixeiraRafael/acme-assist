"""FastAPI application."""
import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.responses import Response

from app import api, openai_compat
from app.config import settings
from app.model_client import ModelCallError


async def _model_error(_: Request, exc: Exception) -> Response:
    if not isinstance(exc, ModelCallError):  # pragma: no cover - registered by type
        raise exc
    return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})


def _configure_logging() -> None:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(asctime)s %(name)s %(message)s"))
    for name in ("acme_assist", "app.model_client"):
        log = logging.getLogger(name)
        if not log.handlers:
            log.addHandler(handler)
        log.setLevel(logging.INFO)
        log.propagate = False


def create_app() -> FastAPI:
    _configure_logging()
    app = FastAPI(
        title="AcmeAssist API",
        version="0.1.0",
        docs_url="/docs",
        openapi_url="/api/v1/openapi.json",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_exception_handler(ModelCallError, _model_error)

    @app.get("/healthz")
    async def healthz() -> dict[str, str]:
        return {"status": "ok"}

    app.include_router(api.router, prefix="/api/v1")
    app.include_router(openai_compat.router, prefix="/api/v1/openai")
    return app


app = create_app()
