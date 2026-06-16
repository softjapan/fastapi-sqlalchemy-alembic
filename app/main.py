from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.config import get_settings
from app.database.engine import engine
from app.routers import items

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        pass
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )
    app.include_router(items.router, prefix="/api/v1")
    return app


app = create_app()
