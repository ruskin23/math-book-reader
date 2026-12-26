from fastapi import APIRouter, Depends, HTTPException, Response

from math_book_reader.api.deps import get_container
from math_book_reader.api.schemas import ExtractionSummary
from math_book_reader.container import Container
from math_book_reader.db import BookListItem
from math_book_reader.domain import ExtractionRow, TocNode

router = APIRouter(tags=["books"])


@router.get("/books")
async def list_books(c: Container = Depends(get_container)) -> list[BookListItem]:
    return await c.books.list(await c.runs.live_experiment())


@router.get("/books/{book_id}")
async def get_book(book_id: int, c: Container = Depends(get_container)) -> BookListItem:
    for book in await c.books.list(await c.runs.live_experiment()):
        if book.id == book_id:
            return book
    raise HTTPException(404, "book not found")


@router.get("/books/{book_id}/toc")
async def book_toc(book_id: int, c: Container = Depends(get_container)) -> list[TocNode]:
    return await c.content.toc(book_id)


@router.get("/books/{book_id}/extractions")
async def book_extractions(book_id: int, c: Container = Depends(get_container)) -> list[ExtractionSummary]:
    rows = await c.content.extractions(book_id)
    return [
        ExtractionSummary(
            **r.model_dump(exclude={"content", "line_start", "line_end"}), char_count=len(r.content)
        )
        for r in rows
    ]


@router.get("/extractions/{extraction_id}")
async def get_extraction(extraction_id: int, c: Container = Depends(get_container)) -> ExtractionRow:
    row = await c.content.extraction(extraction_id)
    if row is None:
        raise HTTPException(404, "extraction not found")
    return row


@router.get("/books/{book_id}/pdf")
async def book_pdf(book_id: int, c: Container = Depends(get_container)) -> Response:
    book = await c.books.get(book_id)
    if book is None or not c.blob.exists(book.blob_key):
        raise HTTPException(404, "pdf not found")
    return Response(
        c.blob.read_bytes(book.blob_key),
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{book.file_name}"'},
    )
