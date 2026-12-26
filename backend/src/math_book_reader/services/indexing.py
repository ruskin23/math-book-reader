import asyncio
import logging
from itertools import batched

from math_book_reader.adapters.registry import build_experiment
from math_book_reader.config import Settings
from math_book_reader.db import ContentRepo, Database, RunsRepo
from math_book_reader.domain import EmbeddedChunk

from .experiments import list_experiments, load_experiment
from .jobs import ProgressFn
from .search import SearchService

logger = logging.getLogger(__name__)

BATCH_SIZE = 64


class IndexingService:
    def __init__(
        self,
        settings: Settings,
        db: Database,
        runs: RunsRepo,
        content: ContentRepo,
        search: SearchService,
    ) -> None:
        self._settings = settings
        self._db = db
        self._runs = runs
        self._content = content
        self._search = search

    async def experiments(self) -> list[dict]:
        live = await self._runs.live_experiment()
        counts = await self._runs.counts()
        out = []
        for name in list_experiments(self._settings.experiments_dir):
            exp = load_experiment(name, self._settings.experiments_dir)
            out.append(
                {
                    "name": name,
                    "live": name == live,
                    "embedder": exp.embedder.type,
                    "chunker": exp.chunker.type,
                    "store": exp.store.type,
                    "retriever": exp.retriever.type,
                    "runs": counts.get(name, {}),
                }
            )
        return out

    async def embed(
        self,
        name: str,
        on_progress: ProgressFn | None = None,
        book_ids: list[int] | None = None,
    ) -> dict[str, int]:
        exp = load_experiment(name, self._settings.experiments_dir)
        embedder, chunker, store, _ = await asyncio.to_thread(build_experiment, exp, self._db)
        await store.ensure_ready(embedder.dim)

        if book_ids is None:
            targets = await self._runs.books_needing_run(name)
        else:
            targets = [{"id": b, "title": f"book {b}"} for b in book_ids]

        ok = failed = 0
        for i, target in enumerate(targets):
            book_id = target["id"]
            if on_progress:
                await on_progress(i, len(targets), target["title"])
            await self._runs.start(name, book_id, embedder.name, chunker.name, store.name)
            try:
                rows = await self._content.extractions(book_id)
                chunks = list(chunker.chunk(rows))
                await store.delete_by_book(book_id)
                for batch in batched(chunks, BATCH_SIZE):
                    vectors = await asyncio.to_thread(embedder.embed_documents, [c.text for c in batch])
                    await store.upsert([EmbeddedChunk(chunk=c, vector=v) for c, v in zip(batch, vectors)])
                await self._runs.finish(name, book_id, len(chunks))
                ok += 1
            except Exception as exc:
                logger.exception("embedding failed for book %s", book_id)
                await self._runs.fail(name, book_id, f"{type(exc).__name__}: {exc}")
                failed += 1
        if on_progress:
            await on_progress(len(targets), len(targets), f"{ok} embedded, {failed} failed")
        return {"processed": ok, "failed": failed}

    async def promote(self, name: str) -> None:
        load_experiment(name, self._settings.experiments_dir)
        await self._runs.set_live_experiment(name)
        self._search.invalidate()
