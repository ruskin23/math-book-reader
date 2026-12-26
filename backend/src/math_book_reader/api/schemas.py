from pydantic import Field

from math_book_reader.domain import Schema


class ExtractionSummary(Schema):
    id: int
    book_id: int
    toc_id: int | None
    heading: str
    heading_path: str
    level: int
    page_start: int
    page_end: int
    char_count: int


class SearchRequest(Schema):
    query: str = Field(min_length=1)
    k: int | None = None
    book_ids: list[int] | None = None
    levels: list[int] | None = None


class ChatRequest(Schema):
    session_id: str
    text: str = Field(min_length=1)


class LibrarySummary(Schema):
    segmentation: dict[str, int]
    toc: dict[str, int]
    live_experiment: str | None
