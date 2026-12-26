from dataclasses import dataclass

from math_book_reader.ports import Embedder

from .content_extractor import build_extractions
from .heading_locator import HeadingLocator
from .models import TOC, Extraction, Metadata, Pages
from .pdf_reader import (
    TOCNotFoundError,
    extract_all_pages,
    extract_metadata,
    extract_toc,
    open_pdf,
)
from .text_processing import build_page_content, find_repeating_patterns, mark_headers_footers


@dataclass
class ExtractionParams:
    max_toc_depth: int = 3
    min_heading_confidence: float = 0.6
    search_adjacent_pages: bool = True
    header_zone_ratio: float = 0.08
    footer_zone_ratio: float = 0.10
    min_repetition_ratio: float = 0.5
    header_footer_sample_pages: int = 20


@dataclass
class ExtractedBook:
    metadata: Metadata
    pages: Pages
    toc: TOC | None
    extractions: list[Extraction]

    @property
    def toc_status(self) -> str:
        if self.toc is None:
            return "none"
        return "embedded" if self.extractions else "unmatched"


def extract_book(
    data: bytes, file_name: str, heading_embedder: Embedder, params: ExtractionParams
) -> ExtractedBook:
    """CPU-bound; call from a worker thread."""
    doc = open_pdf(data, file_name)
    try:
        metadata = extract_metadata(doc)
        try:
            toc: TOC | None = extract_toc(doc, max_depth=params.max_toc_depth)
        except TOCNotFoundError:
            toc = None

        page_list = [
            build_page_content(num, text, blocks, height)
            for num, text, blocks, height in extract_all_pages(doc)
        ]
    finally:
        doc.close()

    sample = page_list[: min(params.header_footer_sample_pages, len(page_list))]
    repeating = find_repeating_patterns(sample, params.min_repetition_ratio)
    pages = Pages(
        pages=mark_headers_footers(
            page_list,
            header_zone_ratio=params.header_zone_ratio,
            footer_zone_ratio=params.footer_zone_ratio,
            repeating_patterns=repeating,
        )
    )

    extractions: list[Extraction] = []
    if toc is not None:
        locations = HeadingLocator(heading_embedder).locate_all_headings(
            toc=toc,
            pages=pages,
            min_confidence=params.min_heading_confidence,
            search_adjacent=params.search_adjacent_pages,
        )
        extractions = build_extractions(locations, pages)

    return ExtractedBook(metadata=metadata, pages=pages, toc=toc, extractions=extractions)
