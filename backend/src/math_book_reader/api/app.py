from contextlib import asynccontextmanager

from fastapi import APIRouter, FastAPI
from fastapi.middleware.cors import CORSMiddleware

from math_book_reader.config import Settings, setup_logging
from math_book_reader.container import build_container

from .routers import books, chat, indexing, jobs, library, search


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = Settings()
    setup_logging(settings.log_level)
    app.state.container = await build_container(settings)
    yield
    await app.state.container.close()


def create_app() -> FastAPI:
    app = FastAPI(title="math-book-reader", lifespan=lifespan)
    settings = Settings()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    api = APIRouter(prefix="/api")

    @api.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    for module in (books, library, indexing, jobs, search, chat):
        api.include_router(module.router)
    app.include_router(api)
    return app


app = create_app()
