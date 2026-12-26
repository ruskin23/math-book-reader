from fastapi import APIRouter, Depends, HTTPException

from math_book_reader.api.deps import get_container
from math_book_reader.container import Container
from math_book_reader.domain import Job

router = APIRouter(prefix="/jobs", tags=["jobs"])


@router.get("")
async def recent(c: Container = Depends(get_container)) -> list[Job]:
    return await c.jobs.recent()


@router.get("/{job_id}")
async def get_job(job_id: int, c: Container = Depends(get_container)) -> Job:
    job = await c.jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "job not found")
    return job
