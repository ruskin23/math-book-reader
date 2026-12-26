from math_book_reader.domain import EmbeddingRun

from .pool import Database

LIVE_KEY = "live_experiment"


class RunsRepo:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def live_experiment(self) -> str | None:
        async with self._db.connection() as conn:
            cur = await conn.execute("SELECT value FROM app_state WHERE key = %s", (LIVE_KEY,))
            row = await cur.fetchone()
        return row["value"] if row else None

    async def set_live_experiment(self, name: str) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                """
                INSERT INTO app_state (key, value) VALUES (%s, %s)
                ON CONFLICT (key) DO UPDATE SET value = EXCLUDED.value
                """,
                (LIVE_KEY, name),
            )

    async def books_needing_run(self, experiment: str) -> list[dict]:
        """Segmented books that lack a processed run for this experiment and have content."""
        async with self._db.connection() as conn:
            cur = await conn.execute(
                """
                SELECT b.id, b.title
                FROM books b
                WHERE b.segmentation_status = 'processed'
                  AND EXISTS (SELECT 1 FROM extractions e WHERE e.book_id = b.id)
                  AND NOT EXISTS (
                      SELECT 1 FROM embedding_runs r
                      WHERE r.book_id = b.id AND r.experiment = %s AND r.status = 'processed'
                  )
                ORDER BY b.id
                """,
                (experiment,),
            )
            return await cur.fetchall()

    async def start(self, experiment: str, book_id: int, embedder: str, chunker: str, store: str) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                """
                INSERT INTO embedding_runs
                    (experiment, book_id, status, embedder, chunker, store, started_at)
                VALUES (%s, %s, 'processing', %s, %s, %s, NOW())
                ON CONFLICT (experiment, book_id) DO UPDATE SET
                    status = 'processing', embedder = EXCLUDED.embedder,
                    chunker = EXCLUDED.chunker, store = EXCLUDED.store,
                    started_at = NOW(), finished_at = NULL, chunk_count = NULL, error = NULL
                """,
                (experiment, book_id, embedder, chunker, store),
            )

    async def finish(self, experiment: str, book_id: int, chunk_count: int) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                """
                UPDATE embedding_runs
                SET status = 'processed', finished_at = NOW(), chunk_count = %s, error = NULL
                WHERE experiment = %s AND book_id = %s
                """,
                (chunk_count, experiment, book_id),
            )

    async def fail(self, experiment: str, book_id: int, error: str) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                """
                UPDATE embedding_runs
                SET status = 'failed', finished_at = NOW(), error = %s
                WHERE experiment = %s AND book_id = %s
                """,
                (error, experiment, book_id),
            )

    async def for_experiment(self, experiment: str) -> list[EmbeddingRun]:
        async with self._db.connection() as conn:
            cur = await conn.execute(
                "SELECT * FROM embedding_runs WHERE experiment = %s ORDER BY book_id", (experiment,)
            )
            return [EmbeddingRun(**row) for row in await cur.fetchall()]

    async def counts(self) -> dict[str, dict[str, int]]:
        """experiment -> status -> number of books."""
        async with self._db.connection() as conn:
            cur = await conn.execute(
                "SELECT experiment, status, COUNT(*) AS count FROM embedding_runs GROUP BY 1, 2"
            )
            rows = await cur.fetchall()
        out: dict[str, dict[str, int]] = {}
        for row in rows:
            out.setdefault(row["experiment"], {})[row["status"]] = row["count"]
        return out
