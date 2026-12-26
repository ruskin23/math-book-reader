from collections.abc import Iterable, Iterator

from math_book_reader.domain import Chunk, ExtractionRow


class OnePerExtractionChunker:
    name = "one_per_extraction"

    def __init__(self, *, max_chars: int | None = 8000, include_heading: bool = True) -> None:
        self._max_chars = max_chars
        self._include_heading = include_heading

    def chunk(self, rows: Iterable[ExtractionRow]) -> Iterator[Chunk]:
        for row in rows:
            content = row.content or ""
            if self._max_chars is not None:
                content = content[: self._max_chars]
            title = row.heading_path or row.heading
            text = f"{title}\n\n{content}" if self._include_heading and title else content
            if not text.strip():
                continue
            yield Chunk(
                text=text,
                book_id=row.book_id,
                extraction_id=row.id,
                toc_id=row.toc_id,
                heading=row.heading,
                heading_path=row.heading_path,
                level=row.level,
                page_start=row.page_start,
                page_end=row.page_end,
            )
