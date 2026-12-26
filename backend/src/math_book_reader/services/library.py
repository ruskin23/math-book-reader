import asyncio
import hashlib
import logging
from pathlib import PurePosixPath

from math_book_reader.adapters.registry import build_embedder
from math_book_reader.config import Settings
from math_book_reader.db import BooksRepo
from math_book_reader.extraction.pipeline import ExtractionParams, extract_book
from math_book_reader.ports import BlobStore, Embedder

from .jobs import ProgressFn

logger = logging.getLogger(__name__)


def _hash_and_size(blob: BlobStore, key: str) -> tuple[str, int]:
    digest = hashlib.sha256()
    size = 0
    with blob.open(key) as f:
        while chunk := f.read(1024 * 1024):
            digest.update(chunk)
            size += len(chunk)
    return digest.hexdigest(), size


class LibraryService:
    def __init__(self, settings: Settings, blob: BlobStore, books: BooksRepo) -> None:
        self._settings = settings
        self._blob = blob
        self._books = books
        self._heading_embedder: Embedder | None = None

    def _params(self) -> ExtractionParams:
        s = self._settings
        return ExtractionParams(
            max_toc_depth=s.max_toc_depth,
            min_heading_confidence=s.min_heading_confidence,
            search_adjacent_pages=s.search_adjacent_pages,
            header_zone_ratio=s.header_zone_ratio,
            footer_zone_ratio=s.footer_zone_ratio,
            min_repetition_ratio=s.min_repetition_ratio,
            header_footer_sample_pages=s.header_footer_sample_pages,
        )

    def _embedder(self) -> Embedder:
        if self._heading_embedder is None:
            self._heading_embedder = build_embedder(
                "sentence_transformer", {"model": self._settings.heading_model}
            )
        return self._heading_embedder

    async def scan(self) -> dict[str, int]:
        """Registers every PDF in blob storage, keyed by content hash."""
        counts = {"inserted": 0, "updated": 0, "unchanged": 0}
        for key in self._blob.keys():
            if not key.lower().endswith(".pdf"):
                continue
            file_hash, size = await asyncio.to_thread(_hash_and_size, self._blob, key)
            path = PurePosixPath(key)
            action = await self._books.upsert_discovered(
                file_hash=file_hash,
                blob_key=key,
                file_name=path.name,
                file_size=size,
                title=path.stem,
            )
            counts[action] += 1
        return counts

    async def process_book(self, book_id: int) -> bool:
        book = await self._books.get(book_id)
        if book is None:
            raise LookupError(f"book {book_id} not found")
        await self._books.mark_processing(book_id)
        try:
            data = await asyncio.to_thread(self._blob.read_bytes, book.blob_key)
            embedder = await asyncio.to_thread(self._embedder)
            result = await asyncio.to_thread(extract_book, data, book.file_name, embedder, self._params())
            await self._books.save_extraction(book_id, result)
        except Exception as exc:
            logger.exception("processing failed for book %s", book_id)
            await self._books.mark_failed(book_id, f"{type(exc).__name__}: {exc}")
            return False
        return True

    async def process_pending(
        self, on_progress: ProgressFn | None = None, book_ids: list[int] | None = None
    ) -> dict[str, int]:
        ids = book_ids if book_ids is not None else await self._books.pending_ids()
        ok = failed = 0
        for i, book_id in enumerate(ids):
            if on_progress:
                await on_progress(i, len(ids), f"book {book_id}")
            if await self.process_book(book_id):
                ok += 1
            else:
                failed += 1
        if on_progress:
            await on_progress(len(ids), len(ids), f"{ok} processed, {failed} failed")
        return {"processed": ok, "failed": failed}
