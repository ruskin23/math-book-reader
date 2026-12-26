import pytest

from math_book_reader.adapters.registry import build_embedder
from math_book_reader.extraction.pipeline import ExtractionParams, extract_book


@pytest.fixture(scope="module")
def extracted(sample_pdf):
    embedder = build_embedder("sentence_transformer", {"model": "all-MiniLM-L6-v2"})
    return extract_book(sample_pdf.read_bytes(), sample_pdf.name, embedder, ExtractionParams())


def test_metadata_and_pages(extracted):
    assert extracted.metadata.title
    assert len(extracted.pages.pages) == extracted.metadata.num_pages


def test_toc_depth_is_capped(extracted):
    assert extracted.toc is not None
    assert max(e.level for e in extracted.toc.entries) <= ExtractionParams().max_toc_depth


def test_toc_status_embedded(extracted):
    assert extracted.toc_status == "embedded"


def test_extractions_cover_all_levels(extracted):
    assert {e.level for e in extracted.extractions} == {1, 2, 3}


def test_extractions_point_into_toc_and_have_valid_ranges(extracted):
    total_pages = len(extracted.pages.pages)
    for e in extracted.extractions:
        assert 0 <= e.toc_index < len(extracted.toc.entries)
        assert 1 <= e.page_start <= e.page_end <= total_pages
        if e.page_start == e.page_end:
            assert e.line_end >= e.line_start


def test_pdf_without_toc_is_reported_as_none(sample_pdf):
    import pymupdf

    doc = pymupdf.open(stream=sample_pdf.read_bytes(), filetype="pdf")
    doc.set_toc([])
    stripped = doc.tobytes()
    embedder = build_embedder("sentence_transformer", {"model": "all-MiniLM-L6-v2"})
    result = extract_book(stripped, "no-toc.pdf", embedder, ExtractionParams())
    assert result.toc is None
    assert result.extractions == []
    assert result.toc_status == "none"
