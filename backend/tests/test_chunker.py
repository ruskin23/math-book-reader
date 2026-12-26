from math_book_reader.adapters.chunkers.one_per_extraction import OnePerExtractionChunker
from math_book_reader.domain import ExtractionRow


def row(id: int, heading: str = "H", content: str = "c", **over) -> ExtractionRow:
    base = dict(
        id=id,
        book_id=1,
        toc_id=id,
        heading=heading,
        heading_path=heading,
        content=content,
        level=1,
        page_start=1,
        page_end=1,
        line_start=1,
        line_end=1,
    )
    return ExtractionRow(**{**base, **over})


def test_one_chunk_per_extraction_with_metadata():
    out = list(OnePerExtractionChunker().chunk([row(1, "Intro", "Fox."), row(2, "Ch", "More.")]))
    assert [c.extraction_id for c in out] == [1, 2]
    assert [c.toc_id for c in out] == [1, 2]
    assert all(c.text.startswith(c.heading) for c in out)


def test_heading_path_prefixes_text():
    out = list(OnePerExtractionChunker().chunk([row(1, "Subgroups", "x", heading_path="Groups > Subgroups")]))
    assert out[0].text.startswith("Groups > Subgroups\n\n")
    assert out[0].heading_path == "Groups > Subgroups"


def test_blank_rows_are_dropped():
    out = list(OnePerExtractionChunker(include_heading=False).chunk([row(1, "H", ""), row(2, "H", "x")]))
    assert [c.extraction_id for c in out] == [2]


def test_max_chars_truncates():
    out = list(
        OnePerExtractionChunker(max_chars=100, include_heading=False).chunk([row(1, content="x" * 1000)])
    )
    assert len(out[0].text) == 100
