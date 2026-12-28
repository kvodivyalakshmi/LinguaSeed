from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .conversation.api import router as conversation_router
from .conversation.provider import GroqProvider
from .api import router
from .knowledge.api import router as knowledge_router
from .packs.api import router as pack_router
from .config import allowed_origins, database_url
from .database import build_engine


def create_app() -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = build_engine(database_url())
        app.state.engine = engine
        try:
            yield
        finally:
            engine.dispose()

    app = FastAPI(title="LinguaSeed AI", version="0.4.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=allowed_origins(),
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
        expose_headers=["Retry-After"],
    )
    app.include_router(router)
    app.include_router(knowledge_router)
    app.include_router(conversation_router)
    app.include_router(pack_router)
    app.state.provider = GroqProvider()
    return app


app = create_app()
