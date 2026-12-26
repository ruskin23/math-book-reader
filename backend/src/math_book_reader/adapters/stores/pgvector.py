import numpy as np
from psycopg.rows import dict_row

from math_book_reader.db import Database
from math_book_reader.domain import EmbeddedChunk, RetrievalResult, SearchFilters


def table_name(experiment: str) -> str:
    """Experiment names end up in DDL, so only a conservative charset is allowed."""
    name = experiment.lower()
    if not name or any(ch not in "abcdefghijklmnopqrstuvwxyz0123456789_" for ch in name):
        raise ValueError(f"experiment name must match [a-z0-9_]+; got {experiment!r}")
    return f"embeddings_{name}"


class PgvectorStore:
    def __init__(self, *, experiment: str, db: Database, distance: str = "cosine") -> None:
        if distance != "cosine":
            raise ValueError("pgvector store only supports distance='cosine'")
        self._db = db
        self._table = table_name(experiment)
        self.name = f"pgvector:{self._table}"

    async def ensure_ready(self, dim: int) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                f"""
                CREATE TABLE IF NOT EXISTS {self._table} (
                    id             SERIAL PRIMARY KEY,
                    book_id        INT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
                    extraction_id  INT NOT NULL REFERENCES extractions(id) ON DELETE CASCADE,
                    toc_id         INT REFERENCES toc(id) ON DELETE SET NULL,
                    sub_index      INT NOT NULL DEFAULT 0,
                    heading        TEXT NOT NULL,
                    heading_path   TEXT NOT NULL,
                    level          INT NOT NULL,
                    page_start     INT NOT NULL,
                    page_end       INT NOT NULL,
                    text           TEXT NOT NULL,
                    embedding      vector({dim}) NOT NULL,
                    UNIQUE (extraction_id, sub_index)
                )
                """
            )
            await conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{self._table}_book ON {self._table}(book_id)")
            await conn.execute(f"CREATE INDEX IF NOT EXISTS idx_{self._table}_level ON {self._table}(level)")

    async def upsert(self, chunks: list[EmbeddedChunk]) -> None:
        if not chunks:
            return
        rows = [
            (
                c.chunk.book_id,
                c.chunk.extraction_id,
                c.chunk.toc_id,
                c.chunk.sub_index,
                c.chunk.heading,
                c.chunk.heading_path,
                c.chunk.level,
                c.chunk.page_start,
                c.chunk.page_end,
                c.chunk.text,
                c.vector,
            )
            for c in chunks
        ]
        async with self._db.connection() as conn:
            async with conn.cursor() as cur:
                await cur.executemany(
                    f"""
                    INSERT INTO {self._table}
                        (book_id, extraction_id, toc_id, sub_index, heading, heading_path,
                         level, page_start, page_end, text, embedding)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (extraction_id, sub_index) DO UPDATE SET
                        book_id      = EXCLUDED.book_id,
                        toc_id       = EXCLUDED.toc_id,
                        heading      = EXCLUDED.heading,
                        heading_path = EXCLUDED.heading_path,
                        level        = EXCLUDED.level,
                        page_start   = EXCLUDED.page_start,
                        page_end     = EXCLUDED.page_end,
                        text         = EXCLUDED.text,
                        embedding    = EXCLUDED.embedding
                    """,
                    rows,
                )

    async def search(
        self, query_vector: np.ndarray, k: int, filters: SearchFilters | None = None
    ) -> list[RetrievalResult]:
        where: list[str] = []
        filter_params: list = []
        if filters and filters.book_ids:
            where.append("e.book_id = ANY(%s)")
            filter_params.append(filters.book_ids)
        if filters and filters.levels:
            where.append("e.level = ANY(%s)")
            filter_params.append(filters.levels)
        where_sql = f"WHERE {' AND '.join(where)}" if where else ""
        sql = f"""
            SELECT e.id AS chunk_id,
                   1 - (e.embedding <=> %s) AS score,
                   e.text, e.book_id, b.title AS book_title,
                   e.extraction_id, e.toc_id, e.heading, e.heading_path,
                   e.level, e.page_start, e.page_end
            FROM {self._table} e
            JOIN books b ON b.id = e.book_id
            {where_sql}
            ORDER BY e.embedding <=> %s
            LIMIT %s
        """
        params = [query_vector, *filter_params, query_vector, k]
        async with self._db.connection() as conn:
            async with conn.cursor(row_factory=dict_row) as cur:
                await cur.execute(sql, params)
                rows = await cur.fetchall()
        return [RetrievalResult(**row) for row in rows]

    async def delete_by_book(self, book_id: int) -> None:
        async with self._db.connection() as conn:
            await conn.execute(f"DELETE FROM {self._table} WHERE book_id = %s", (book_id,))
