from math_book_reader.domain import ExtractionRow, TocNode

from .pool import Database


class ContentRepo:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def toc(self, book_id: int) -> list[TocNode]:
        async with self._db.connection() as conn:
            cur = await conn.execute(
                """
                SELECT t.id, t.book_id, t.level, t.title, t.page_number, t.parent_id,
                       e.id AS extraction_id
                FROM toc t
                LEFT JOIN extractions e ON e.toc_id = t.id
                WHERE t.book_id = %s
                ORDER BY t.id
                """,
                (book_id,),
            )
            return [TocNode(**row) for row in await cur.fetchall()]

    async def extractions(self, book_id: int) -> list[ExtractionRow]:
        """Extractions in document order, each with its TOC heading path."""
        nodes = {n.id: n for n in await self.toc(book_id)}
        async with self._db.connection() as conn:
            cur = await conn.execute(
                """
                SELECT id, book_id, toc_id, heading, COALESCE(content, '') AS content, level,
                       page_start, page_end, line_start, line_end
                FROM extractions
                WHERE book_id = %s
                ORDER BY page_start, line_start, id
                """,
                (book_id,),
            )
            rows = await cur.fetchall()
        return [ExtractionRow(**row, heading_path=_heading_path(row, nodes)) for row in rows]

    async def extraction(self, extraction_id: int) -> ExtractionRow | None:
        async with self._db.connection() as conn:
            cur = await conn.execute("SELECT book_id FROM extractions WHERE id = %s", (extraction_id,))
            found = await cur.fetchone()
        if found is None:
            return None
        rows = await self.extractions(found["book_id"])
        return next((r for r in rows if r.id == extraction_id), None)


def _heading_path(row: dict, nodes: dict[int, TocNode]) -> str:
    parts: list[str] = []
    node = nodes.get(row["toc_id"]) if row["toc_id"] else None
    while node is not None:
        parts.append(node.title)
        node = nodes.get(node.parent_id) if node.parent_id else None
    return " > ".join(reversed(parts)) or row["heading"]
