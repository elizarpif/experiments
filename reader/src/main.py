import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from src.api.error_handlers import register_error_handlers
from src.api.routers import auth, text, vocab
from src.api.routers.static import build_static_router
from src.config.container import Container, build_container
from src.config.settings import Settings, load_settings

logger = logging.getLogger("uvicorn.error")


def create_app(settings: Settings | None = None, container: Container | None = None) -> FastAPI:
    """Build the app. Pass a ready `container` (tests) to skip heavy startup."""
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if container is None:
            from src.infra.argos_translator import ensure_argos_package
            from src.infra.db import init_db
            init_db(settings.db_path)
            app.state.container = build_container(settings)
            try:
                ensure_argos_package("en", "ru")
                ensure_argos_package("es", "en")
            except Exception as e:
                logger.error(f"Ошибка загрузки пакетов Argos: {e}")
        yield

    app = FastAPI(lifespan=lifespan)
    if container is not None:
        app.state.container = container

    register_error_handlers(app)
    app.include_router(build_static_router(Path(settings.static_dir)))
    app.mount("/static", StaticFiles(directory=settings.static_dir), name="static")
    app.include_router(auth.router)
    app.include_router(vocab.router)
    app.include_router(text.router)
    return app


app = create_app()
