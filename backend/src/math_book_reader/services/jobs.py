import asyncio
import logging
from collections.abc import Awaitable, Callable

from math_book_reader.db import JobsRepo
from math_book_reader.domain import Job

ProgressFn = Callable[[int, int, str], Awaitable[None]]
Work = Callable[[ProgressFn], Awaitable[str | None]]

logger = logging.getLogger(__name__)


class JobAlreadyRunning(Exception):
    pass


class JobRunner:
    """Runs long work as background tasks and records progress in the jobs table."""

    def __init__(self, jobs: JobsRepo) -> None:
        self._jobs = jobs
        self._tasks: dict[str, asyncio.Task] = {}

    async def start(self, kind: str, work: Work, detail: str | None = None) -> Job:
        running = self._tasks.get(kind)
        if running is not None and not running.done():
            raise JobAlreadyRunning(kind)
        job = await self._jobs.create(kind, detail=detail)
        task = asyncio.create_task(self._run(job.id, work))
        self._tasks[kind] = task
        return job

    async def _run(self, job_id: int, work: Work) -> None:
        async def progress(done: int, total: int, detail: str) -> None:
            await self._jobs.progress(job_id, done, total, detail)

        try:
            detail = await work(progress)
            await self._jobs.finish(job_id, detail)
        except Exception as exc:
            logger.exception("job %s failed", job_id)
            await self._jobs.fail(job_id, str(exc))

    async def wait_all(self) -> None:
        await asyncio.gather(*self._tasks.values(), return_exceptions=True)

    def cancel_all(self) -> None:
        for task in self._tasks.values():
            task.cancel()
