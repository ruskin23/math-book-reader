"""Models for PDF textbook extraction."""

from pydantic import BaseModel, Field


class Metadata(BaseModel):
    """Book metadata extracted from PDF."""

    title: str
    num_pages: int
    authors: list[str] | None = None
    subject: str | None = None
    creator: str | None = None


class TOCEntry(BaseModel):
    """Single table of contents entry."""

    level: int = Field(ge=1, description="Hierarchy depth: 1=chapter, 2=section, etc.")
    title: str
    page_number: int = Field(ge=1)
    parent_index: int | None = None


class TOC(BaseModel):
    """Complete table of contents."""

    entries: list[TOCEntry]
    max_level: int = Field(ge=1, default=3)


class LineInfo(BaseModel):
    """A single non-blank text line on a page.

    Built by split_text_to_lines() during page extraction. The is_header and
    is_footer flags start as False and are set by mark_headers_footers() during
    the detection phase. Downstream code calls get_content_lines() to filter
    out marked lines.

    Attributes:
        line_number: 1-indexed position among non-blank lines on the page.
        text: Stripped text content of the line.
        is_header: True if the line was identified as a repeating header.
            Set by mark_headers_footers(), default False.
        is_footer: True if the line was identified as a repeating footer.
            Set by mark_headers_footers(), default False.
        y_position: Normalized vertical position on the page (0.0 = top,
            1.0 = bottom). None when the line couldn't be matched to a
            PyMuPDF text block, causing mark_headers_footers() to use
            the fallback line-index method.
    """

    line_number: int
    text: str
    is_header: bool = False
    is_footer: bool = False
    y_position: float | None = None


class PageContent(BaseModel):
    """Content of a single PDF page as structured lines.

    Built by build_page_content() during extraction. After header/footer
    detection, the lines list contains LineInfo objects with is_header/is_footer
    flags set. Use get_content_lines() to retrieve only body lines.

    Attributes:
        page_number: 1-indexed PDF page number.
        lines: Ordered non-blank lines with optional header/footer flags.
        raw_text: Original full-page text as extracted by PyMuPDF (unprocessed).
    """

    page_number: int
    lines: list[LineInfo]
    raw_text: str


class Pages(BaseModel):
    """All pages from a book."""

    pages: list[PageContent]


class HeadingLocation(BaseModel):
    """Precise location of a heading in the document."""

    toc_index: int
    heading: str
    level: int
    page_number: int
    line_number: int
    confidence: float


class ContentRange(BaseModel):
    """Range defining where content starts and ends."""

    heading: str
    level: int
    page_start: int
    line_start: int
    page_end: int
    line_end: int


class Extraction(BaseModel):
    """Final heading-content extraction result."""

    toc_index: int
    heading: str
    content: str
    level: int
    page_start: int
    page_end: int
    line_start: int
    line_end: int
