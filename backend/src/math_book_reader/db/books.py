from math_book_reader.domain import Book
from math_book_reader.extraction.pipeline import ExtractedBook

from .pool import Database


class BookListItem(Book):
    extraction_count: int = 0
    index_status: str | None = None
    chunk_count: int | None = None


_BOOK_COLUMNS = """
    b.id, b.title, b.authors, b.total_pages, b.file_hash, b.blob_key, b.file_name,
    b.file_size, b.segmentation_status, b.segmentation_error, b.toc_status,
    b.toc_entry_count, b.headings_located, b.discovered_at, b.segmented_at
"""


class BooksRepo:
    def __init__(self, db: Database) -> None:
        self._db = db

    async def upsert_discovered(
        self, *, file_hash: str, blob_key: str, file_name: str, file_size: int, title: str
    ) -> str:
        """Returns 'inserted', 'updated' or 'unchanged'."""
        async with self._db.connection() as conn:
            cur = await conn.execute(
                "SELECT id, blob_key, file_name, file_size FROM books WHERE file_hash = %s",
                (file_hash,),
            )
            row = await cur.fetchone()
            if row is None:
                await conn.execute(
                    """
                    INSERT INTO books (title, file_hash, blob_key, file_name, file_size)
                    VALUES (%s, %s, %s, %s, %s)
                    """,
                    (title, file_hash, blob_key, file_name, file_size),
                )
                return "inserted"
            if (row["blob_key"], row["file_name"], row["file_size"]) == (
                blob_key,
                file_name,
                file_size,
            ):
                return "unchanged"
            await conn.execute(
                "UPDATE books SET blob_key = %s, file_name = %s, file_size = %s WHERE id = %s",
                (blob_key, file_name, file_size, row["id"]),
            )
            return "updated"

    async def get(self, book_id: int) -> Book | None:
        async with self._db.connection() as conn:
            cur = await conn.execute(f"SELECT {_BOOK_COLUMNS} FROM books b WHERE b.id = %s", (book_id,))
            row = await cur.fetchone()
        return Book(**row) if row else None

    async def list(self, live_experiment: str | None) -> list[BookListItem]:
        async with self._db.connection() as conn:
            cur = await conn.execute(
                f"""
                SELECT {_BOOK_COLUMNS},
                       (SELECT COUNT(*) FROM extractions e WHERE e.book_id = b.id) AS extraction_count,
                       r.status AS index_status,
                       r.chunk_count
                FROM books b
                LEFT JOIN embedding_runs r
                       ON r.book_id = b.id AND r.experiment = %s
                ORDER BY b.title
                """,
                (live_experiment,),
            )
            rows = await cur.fetchall()
        return [BookListItem(**row) for row in rows]

    async def pending_ids(self) -> list[int]:
        async with self._db.connection() as conn:
            cur = await conn.execute(
                "SELECT id FROM books WHERE segmentation_status = 'pending' ORDER BY discovered_at, id"
            )
            return [row["id"] for row in await cur.fetchall()]

    async def mark_processing(self, book_id: int) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                "UPDATE books SET segmentation_status = 'processing', segmentation_error = NULL WHERE id = %s",
                (book_id,),
            )

    async def mark_failed(self, book_id: int, error: str) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                "UPDATE books SET segmentation_status = 'failed', segmentation_error = %s WHERE id = %s",
                (error, book_id),
            )

    async def reset_to_pending(self, book_id: int) -> None:
        async with self._db.connection() as conn:
            await conn.execute(
                "UPDATE books SET segmentation_status = 'pending', segmentation_error = NULL WHERE id = %s",
                (book_id,),
            )

    async def save_extraction(self, book_id: int, result: ExtractedBook) -> None:
        """Replaces all extracted content for the book in one transaction."""
        toc_entries = result.toc.entries if result.toc else []
        async with self._db.connection() as conn:
            for table in ("embedding_runs", "extractions", "toc", "pages"):
                await conn.execute(f"DELETE FROM {table} WHERE book_id = %s", (book_id,))

            await conn.execute(
                """
                UPDATE books
                SET title = %s, authors = %s, total_pages = %s,
                    toc_status = %s, toc_entry_count = %s, headings_located = %s,
                    segmentation_status = 'processed', segmentation_error = NULL,
                    segmented_at = NOW()
                WHERE id = %s
                """,
                (
                    result.metadata.title.replace("\x00", ""),
                    result.metadata.authors,
                    result.metadata.num_pages,
                    result.toc_status,
                    len(toc_entries),
                    len(result.extractions),
                    book_id,
                ),
            )

            async with conn.cursor() as cur:
                await cur.executemany(
                    """
                    INSERT INTO pages (book_id, page_number, content, total_lines)
                    VALUES (%s, %s, %s, %s)
                    """,
                    [
                        (book_id, p.page_number, p.raw_text.replace("\x00", ""), len(p.lines))
                        for p in result.pages.pages
                    ],
                )

            toc_ids: list[int] = []
            for entry in toc_entries:
                parent_id = toc_ids[entry.parent_index] if entry.parent_index is not None else None
                cur = await conn.execute(
                    """
                    INSERT INTO toc (book_id, level, title, page_number, parent_id)
                    VALUES (%s, %s, %s, %s, %s) RETURNING id
                    """,
                    (book_id, entry.level, entry.title.replace("\x00", ""), entry.page_number, parent_id),
                )
                toc_ids.append((await cur.fetchone())["id"])

            async with conn.cursor() as cur:
                await cur.executemany(
                    """
                    INSERT INTO extractions
                        (book_id, toc_id, heading, content, level,
                         page_start, page_end, line_start, line_end)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    [
                        (
                            book_id,
                            toc_ids[e.toc_index],
                            e.heading.replace("\x00", ""),
                            e.content.replace("\x00", ""),
                            e.level,
                            e.page_start,
                            e.page_end,
                            e.line_start,
                            e.line_end,
                        )
                        for e in result.extractions
                    ],
                )

    async def summary(self) -> dict[str, dict[str, int]]:
        async with self._db.connection() as conn:
            cur = await conn.execute(
                "SELECT segmentation_status AS key, COUNT(*) AS count FROM books GROUP BY 1"
            )
            segmentation = {r["key"]: r["count"] for r in await cur.fetchall()}
            cur = await conn.execute("SELECT toc_status AS key, COUNT(*) AS count FROM books GROUP BY 1")
            toc = {r["key"]: r["count"] for r in await cur.fetchall()}
        return {"segmentation": segmentation, "toc": toc}

    async def reset_stale(self) -> None:
        """Books left mid-processing by a previous process go back to pending."""
        async with self._db.connection() as conn:
            await conn.execute(
                "UPDATE books SET segmentation_status = 'pending' WHERE segmentation_status = 'processing'"
            )
