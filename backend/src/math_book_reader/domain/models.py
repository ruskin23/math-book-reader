from datetime import datetime
from typing import Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict


class Schema(BaseModel):
    """Base for models that cross the API; fields with defaults are still always sent."""

    model_config = ConfigDict(json_schema_serialization_defaults_required=True)


SegmentationStatus = Literal["pending", "processing", "processed", "failed"]
TocStatus = Literal["unknown", "embedded", "none", "unmatched"]
RunStatus = Literal["pending", "processing", "processed", "failed"]
JobStatus = Literal["running", "done", "failed"]


class Book(Schema):
    id: int
    title: str
    authors: list[str] | None = None
    total_pages: int | None = None
    file_hash: str
    blob_key: str
    file_name: str
    file_size: int
    segmentation_status: SegmentationStatus
    segmentation_error: str | None = None
    toc_status: TocStatus
    toc_entry_count: int = 0
    headings_located: int = 0
    discovered_at: datetime
    segmented_at: datetime | None = None


class TocNode(Schema):
    id: int
    book_id: int
    level: int
    title: str
    page_number: int | None
    parent_id: int | None
    extraction_id: int | None = None


class ExtractionRow(Schema):
    """An extraction joined with its position in the TOC hierarchy."""

    id: int
    book_id: int
    toc_id: int | None
    heading: str
    heading_path: str
    content: str
    level: int
    page_start: int
    page_end: int
    line_start: int
    line_end: int


class Chunk(Schema):
    text: str
    book_id: int
    extraction_id: int
    toc_id: int | None
    sub_index: int = 0
    heading: str
    heading_path: str
    level: int
    page_start: int
    page_end: int


class EmbeddedChunk(Schema):
    model_config = ConfigDict(arbitrary_types_allowed=True)

    chunk: Chunk
    vector: np.ndarray


class SearchFilters(Schema):
    book_ids: list[int] | None = None
    levels: list[int] | None = None


class RetrievalResult(Schema):
    chunk_id: int
    score: float
    text: str
    book_id: int
    book_title: str
    extraction_id: int
    toc_id: int | None
    heading: str
    heading_path: str
    level: int
    page_start: int
    page_end: int


class AdapterSpec(Schema):
    """One adapter selection: a `type` plus adapter-specific options."""

    model_config = ConfigDict(extra="allow")
    type: str

    @property
    def options(self) -> dict[str, Any]:
        return {k: v for k, v in self.model_dump().items() if k != "type"}


class ExperimentConfig(Schema):
    name: str
    embedder: AdapterSpec
    chunker: AdapterSpec
    store: AdapterSpec
    retriever: AdapterSpec


class EmbeddingRun(Schema):
    experiment: str
    book_id: int
    status: RunStatus
    embedder: str
    chunker: str
    store: str
    chunk_count: int | None = None
    started_at: datetime | None = None
    finished_at: datetime | None = None
    error: str | None = None


class Job(Schema):
    id: int
    kind: str
    status: JobStatus
    detail: str | None = None
    total: int = 0
    done: int = 0
    error: str | None = None
    created_at: datetime
    finished_at: datetime | None = None
