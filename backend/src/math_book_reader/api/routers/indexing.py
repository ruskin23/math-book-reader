from fastapi import APIRouter, Depends, HTTPException

from math_book_reader.api.deps import get_container
from math_book_reader.container import Container
from math_book_reader.domain import Job
from math_book_reader.services.experiments import list_experiments
from math_book_reader.services.jobs import JobAlreadyRunning

router = APIRouter(tags=["indexing"])


@router.get("/experiments")
async def experiments(c: Container = Depends(get_container)) -> list[dict]:
    return await c.indexing.experiments()


@router.post("/experiments/{name}/embed")
async def embed(name: str, c: Container = Depends(get_container)) -> Job:
    if name not in list_experiments(c.settings.experiments_dir):
        raise HTTPException(404, "experiment not found")

    async def work(progress) -> str:
        result = await c.indexing.embed(name, progress)
        return f"{result['processed']} embedded, {result['failed']} failed"

    try:
        return await c.runner.start("embed", work, detail=name)
    except JobAlreadyRunning:
        raise HTTPException(409, "embedding is already running") from None


@router.post("/experiments/{name}/promote")
async def promote(name: str, c: Container = Depends(get_container)) -> dict[str, str]:
    if name not in list_experiments(c.settings.experiments_dir):
        raise HTTPException(404, "experiment not found")
    await c.indexing.promote(name)
    return {"live_experiment": name}
