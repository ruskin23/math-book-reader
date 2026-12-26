from math_book_reader.domain import RetrievalResult, SearchFilters
from math_book_reader.ports import Embedder, VectorStore


class DenseRetriever:
    def __init__(self, *, embedder: Embedder, store: VectorStore, k: int = 10) -> None:
        self._embedder = embedder
        self._store = store
        self._default_k = k
        self.name = f"dense(k={k})"

    async def retrieve(
        self, query: str, k: int | None = None, filters: SearchFilters | None = None
    ) -> list[RetrievalResult]:
        vector = self._embedder.embed_query(query)
        return await self._store.search(vector, k or self._default_k, filters)
