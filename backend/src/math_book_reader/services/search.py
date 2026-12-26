import asyncio

from math_book_reader.adapters.registry import build_experiment
from math_book_reader.config import Settings
from math_book_reader.db import Database, RunsRepo
from math_book_reader.domain import RetrievalResult, SearchFilters
from math_book_reader.ports import Retriever

from .experiments import load_experiment


class NoLiveExperiment(Exception):
    pass


class SearchService:
    """Serves queries from the live experiment's retriever."""

    def __init__(self, settings: Settings, db: Database, runs: RunsRepo) -> None:
        self._settings = settings
        self._db = db
        self._runs = runs
        self._retriever: tuple[str, Retriever] | None = None
        self._lock = asyncio.Lock()

    def invalidate(self) -> None:
        self._retriever = None

    async def live_name(self) -> str:
        name = await self._runs.live_experiment()
        if name is None:
            raise NoLiveExperiment("no live experiment; embed and promote one first")
        return name

    async def _live(self) -> Retriever:
        name = await self.live_name()
        async with self._lock:
            if self._retriever is None or self._retriever[0] != name:
                exp = load_experiment(name, self._settings.experiments_dir)
                *_, retriever = await asyncio.to_thread(build_experiment, exp, self._db)
                self._retriever = (name, retriever)
            return self._retriever[1]

    async def search(
        self, query: str, k: int | None = None, filters: SearchFilters | None = None
    ) -> list[RetrievalResult]:
        retriever = await self._live()
        k = max(1, min(k or self._settings.default_k, self._settings.max_k))
        return await retriever.retrieve(query, k, filters)
