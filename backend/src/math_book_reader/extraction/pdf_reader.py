"""PDF reading and extraction using PyMuPDF."""

from pathlib import Path

import pymupdf

from .models import TOC, Metadata, TOCEntry


class TOCNotFoundError(Exception):
    """Raised when PDF has no extractable TOC."""

    pass


def open_pdf(data: bytes, name: str = "book.pdf") -> pymupdf.Document:
    """Open a PDF held in memory."""
    return pymupdf.open(stream=data, filetype="pdf", filename=name)


def extract_metadata(doc: pymupdf.Document) -> Metadata:
    """Extract book metadata from PDF."""
    meta = doc.metadata

    title = meta.get("title", "").strip()
    if not title:
        title = Path(doc.name).stem

    # Parse authors - often comma or semicolon separated
    authors_str = meta.get("author", "")
    authors = None
    if authors_str:
        # Try semicolon first, then comma
        if ";" in authors_str:
            authors = [a.strip() for a in authors_str.split(";") if a.strip()]
        elif "," in authors_str:
            authors = [a.strip() for a in authors_str.split(",") if a.strip()]
        else:
            authors = [authors_str.strip()]

    return Metadata(
        title=title,
        num_pages=doc.page_count,
        authors=authors,
        subject=meta.get("subject"),
        creator=meta.get("creator"),
    )


def extract_toc(doc: pymupdf.Document, max_depth: int = 3) -> TOC:
    """
    Extract table of contents from PDF.

    Uses doc.get_toc() which returns List[Tuple[level, title, page_number]].
    Filters entries where level <= max_depth.
    """
    raw_toc = doc.get_toc()

    if not raw_toc:
        raise TOCNotFoundError("PDF has no table of contents")

    entries: list[TOCEntry] = []
    # Track last entry at each level to compute parent_index

    for level, title, page_num in raw_toc:
        if level > max_depth:
            continue

        # Find parent index
        parent_index: int | None = None
        if level > 1:
            # Look for most recent entry at level-1
            for i in range(len(entries) - 1, -1, -1):
                if entries[i].level == level - 1:
                    parent_index = i
                    break

        entries.append(
            TOCEntry(
                level=level,
                title=title.strip(),
                page_number=page_num,
                parent_index=parent_index,
            )
        )

    if not entries:
        raise TOCNotFoundError(f"No TOC entries found at depth <= {max_depth}")

    max_level = max(e.level for e in entries)

    return TOC(entries=entries, max_level=max_level)


def extract_page_text(doc: pymupdf.Document, page_num: int) -> tuple[str, list[dict], float]:
    """
    Extract text from a single page.

    Args:
        doc: PDF document
        page_num: 0-indexed page number

    Returns:
        (raw_text, text_blocks, page_height)
        text_blocks contains dicts with 'text', 'bbox' for position info.
    """
    page = doc[page_num]
    page_height = page.rect.height

    # Get raw text
    raw_text = page.get_text("text")

    # Get structured text with positions
    text_dict = page.get_text("dict")
    blocks = []

    for block in text_dict.get("blocks", []):
        if block.get("type") == 0:  # Text block
            block_text = ""
            for line in block.get("lines", []):
                for span in line.get("spans", []):
                    block_text += span.get("text", "")
                block_text += "\n"

            blocks.append(
                {
                    "text": block_text.strip(),
                    "bbox": block.get("bbox"),  # (x0, y0, x1, y1)
                }
            )

    return raw_text, blocks, page_height


def extract_all_pages(
    doc: pymupdf.Document,
) -> list[tuple[int, str, list[dict], float]]:
    """
    Extract text from all pages.

    Returns:
        List of (page_number, raw_text, text_blocks, page_height)
        Page numbers are 1-indexed for user-facing consistency.
    """
    pages = []
    for i in range(doc.page_count):
        raw_text, blocks, page_height = extract_page_text(doc, i)
        pages.append((i + 1, raw_text, blocks, page_height))  # 1-indexed
    return pages
