from math_book_reader.domain import Job

from .pool import Database


class JobsRepo:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def create(self, kind: str, detail: str | None = None) -> Job:
        async with self._db.connection() as conn:
            cur = await conn.execute(
                "INSERT INTO jobs (kind, detail) VALUES (%s, %s) RETURNING *",
                (kind, detail),
            )
            return Job(**await cur.fetchone())

    async def progress(self, job_id: int, done: int, total: int, detail: str | None = None) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                "UPDATE jobs SET done = %s, total = %s, detail = COALESCE(%s, detail) WHERE id = %s",
                (done, total, detail, job_id),
            )

    async def finish(self, job_id: int, detail: str | None = None) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                """
                UPDATE jobs SET status = 'done', finished_at = NOW(),
                       detail = COALESCE(%s, detail), done = total
                WHERE id = %s
                """,
                (detail, job_id),
            )

    async def fail(self, job_id: int, error: str) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                "UPDATE jobs SET status = 'failed', finished_at = NOW(), error = %s WHERE id = %s",
                (error, job_id),
            )

    async def get(self, job_id: int) -> Job | None:
        async with self._db.connection() as conn:
            cur = await conn.execute("SELECT * FROM jobs WHERE id = %s", (job_id,))
            row = await cur.fetchone()
        return Job(**row) if row else None

    async def recent(self, limit: int = 20) -> list[Job]:
        async with self._db.connection() as conn:
            cur = await conn.execute("SELECT * FROM jobs ORDER BY id DESC LIMIT %s", (limit,))
            return [Job(**row) for row in await cur.fetchall()]

    async def fail_orphaned(self) -> None:
        """Jobs left running by a previous process can never finish."""
        async with self._db.connection() as conn:
            await conn.execute(
                """
                UPDATE jobs SET status = 'failed', finished_at = NOW(), error = 'interrupted'
                WHERE status = 'running'
                """
            )
