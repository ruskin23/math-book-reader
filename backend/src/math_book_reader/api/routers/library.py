from fastapi import APIRouter, Depends, HTTPException

from math_book_reader.api.deps import get_container
from math_book_reader.api.schemas import LibrarySummary
from math_book_reader.container import Container
from math_book_reader.domain import Job
from math_book_reader.services.jobs import JobAlreadyRunning

router = APIRouter(prefix="/library", tags=["library"])


@router.get("/summary")
async def summary(c: Container = Depends(get_container)) -> LibrarySummary:
    counts = await c.books.summary()
    return LibrarySummary(**counts, live_experiment=await c.runs.live_experiment())


@router.post("/scan")
async def scan(c: Container = Depends(get_container)) -> dict[str, int]:
    return await c.library.scan()


@router.post("/process")
async def process_pending(c: Container = Depends(get_container)) -> Job:
    try:
        return await c.runner.start("process", lambda progress: _process(c, progress))
    except JobAlreadyRunning:
        raise HTTPException(409, "processing is already running") from None


@router.post("/books/{book_id}/process")
async def process_book(book_id: int, c: Container = Depends(get_container)) -> Job:
    if await c.books.get(book_id) is None:
        raise HTTPException(404, "book not found")
    try:
        return await c.runner.start(
            "process", lambda progress: _process(c, progress, [book_id]), detail=f"book {book_id}"
        )
    except JobAlreadyRunning:
        raise HTTPException(409, "processing is already running") from None


async def _process(c: Container, progress, book_ids: list[int] | None = None) -> str:
    result = await c.library.process_pending(progress, book_ids)
    return f"{result['processed']} processed, {result['failed']} failed"
