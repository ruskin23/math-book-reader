from fastapi import APIRouter, Depends, HTTPException

from math_book_reader.api.deps import get_container
from math_book_reader.api.schemas import SearchRequest
from math_book_reader.container import Container
from math_book_reader.domain import RetrievalResult, SearchFilters
from math_book_reader.services.search import NoLiveExperiment

router = APIRouter(tags=["search"])


@router.post("/search")
async def search(body: SearchRequest, c: Container = Depends(get_container)) -> list[RetrievalResult]:
    try:
        return await c.search.search(
            body.query, body.k, SearchFilters(book_ids=body.book_ids, levels=body.levels)
        )
    except NoLiveExperiment as exc:
        raise HTTPException(409, str(exc)) from None
