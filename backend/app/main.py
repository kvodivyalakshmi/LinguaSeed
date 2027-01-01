from contextlib import asynccontextmanager
import os
from pathlib import Path
import sqlite3

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.exc import SQLAlchemyError

from .conversation.api import router as conversation_router
from .conversation.provider import GroqProvider
from .api import router
from .knowledge.api import router as knowledge_router
from .packs.api import router as pack_router
from .config import allowed_origins, database_url
from .database import build_engine
from .datasets import router as dataset_router
from .playground import router as playground_router
from .discovery import router as discovery_router


def create_app(*, hosted: bool | None = None, frontend: Path | None = None) -> FastAPI:
    if hosted is None:
        hosted = os.environ.get("LINGUASEED_HOSTED") == "true"

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = build_engine(database_url())
        app.state.engine = engine
        try:
            yield
        finally:
            engine.dispose()

    if hosted:
        from .hosting import HostedBoundary, hosted_storage, public_origin
        app = FastAPI(title="LinguaSeed AI", version="0.4.0", lifespan=hosted_storage,
                      docs_url=None, redoc_url=None, openapi_url=None)
        app.add_middleware(HostedBoundary, origin=public_origin())
    else:
        app = FastAPI(title="LinguaSeed AI", version="0.4.0", lifespan=lifespan)
        app.add_middleware(
            CORSMiddleware,
            allow_origins=allowed_origins(),
            allow_methods=["GET", "POST"],
            allow_headers=["Content-Type"],
            expose_headers=["Retry-After"],
        )
    app.state.hosted = hosted
    app.include_router(router)
    app.include_router(knowledge_router)
    app.include_router(conversation_router)
    app.include_router(pack_router)
    app.include_router(dataset_router)
    app.include_router(playground_router)
    app.include_router(discovery_router)
    app.state.provider = GroqProvider(hosted=hosted)
    if hosted:
        install_frontend(app, frontend or Path(__file__).resolve().parents[2] / "frontend" / "dist")
    return app


def install_frontend(app, root):
    index = root / "index.html"
    sample_path = Path(__file__).resolve().parents[2] / "language-packs" / "fictional-meadow.zip"
    if not index.is_file():
        raise RuntimeError("The hosted frontend build is missing.")
    app.mount("/assets", StaticFiles(directory=root / "assets"))

    @app.get("/language-seed.png")
    def image():
        return FileResponse(root / "language-seed.png")

    @app.get("/fictional-meadow.zip")
    def sample():
        return FileResponse(sample_path, media_type="application/zip")

    @app.get("/")
    @app.get("/languages")
    @app.get("/languages/{route:path}")
    def application():
        return FileResponse(index)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request, error):
        return JSONResponse({"detail": "Check the submitted fields and try again."}, 422)

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request, error):
        if getattr(getattr(error, "orig", None), "sqlite_errorcode", None) == sqlite3.SQLITE_FULL:
            return JSONResponse({"detail": "Temporary storage is full. Export confirmed lessons."}, 507)
        return JSONResponse({"detail": "Storage is temporarily unavailable."}, 503)


app = create_app()
