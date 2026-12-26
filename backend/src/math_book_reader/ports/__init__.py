from collections.abc import Iterable
from typing import BinaryIO, Protocol, runtime_checkable

import numpy as np

from math_book_reader.domain import Chunk, EmbeddedChunk, ExtractionRow, RetrievalResult, SearchFilters


@runtime_checkable
class BlobStore(Protocol):
    """Keyed binary storage for source files."""

    def keys(self) -> Iterable[str]: ...

    def exists(self, key: str) -> bool: ...

    def open(self, key: str) -> BinaryIO: ...

    def read_bytes(self, key: str) -> bytes: ...

    def put(self, key: str, data: bytes) -> None: ...


@runtime_checkable
class Embedder(Protocol):
    name: str
    dim: int

    def embed_documents(self, texts: list[str]) -> np.ndarray:
        """Shape (len(texts), dim)."""
        ...

    def embed_query(self, text: str) -> np.ndarray:
        """Shape (dim,)."""
        ...


@runtime_checkable
class Chunker(Protocol):
    name: str

    def chunk(self, rows: Iterable[ExtractionRow]) -> Iterable[Chunk]: ...


@runtime_checkable
class VectorStore(Protocol):
    name: str

    async def ensure_ready(self, dim: int) -> None: ...

    async def upsert(self, chunks: list[EmbeddedChunk]) -> None: ...

    async def search(
        self, query_vector: np.ndarray, k: int, filters: SearchFilters | None = None
    ) -> list[RetrievalResult]: ...

    async def delete_by_book(self, book_id: int) -> None: ...


@runtime_checkable
class Retriever(Protocol):
    name: str

    async def retrieve(
        self, query: str, k: int = 10, filters: SearchFilters | None = None
    ) -> list[RetrievalResult]: ...
