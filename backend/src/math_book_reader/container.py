from dataclasses import dataclass

from math_book_reader.adapters.blob import create_blob_store
from math_book_reader.config import Settings
from math_book_reader.db import BooksRepo, ChatRepo, ContentRepo, Database, JobsRepo, RunsRepo
from math_book_reader.ports import BlobStore
from math_book_reader.services.chat import ChatService
from math_book_reader.services.indexing import IndexingService
from math_book_reader.services.jobs import JobRunner
from math_book_reader.services.library import LibraryService
from math_book_reader.services.search import SearchService


@dataclass
class Container:
    settings: Settings
    db: Database
    blob: BlobStore
    books: BooksRepo
    content: ContentRepo
    runs: RunsRepo
    jobs: JobsRepo
    chats: ChatRepo
    runner: JobRunner
    library: LibraryService
    indexing: IndexingService
    search: SearchService
    chat: ChatService

    async def close(self) -> None:
        self.runner.cancel_all()
        await self.runner.wait_all()
        await self.db.close()


async def build_container(settings: Settings) -> Container:
    db = Database(settings.database_url)
    await db.open()
    blob = create_blob_store(settings)
    books, content, runs = BooksRepo(db), ContentRepo(db), RunsRepo(db)
    jobs, chats = JobsRepo(db), ChatRepo(db)
    await books.reset_stale()
    await jobs.fail_orphaned()
    search = SearchService(settings, db, runs)
    return Container(
        settings=settings,
        db=db,
        blob=blob,
        books=books,
        content=content,
        runs=runs,
        jobs=jobs,
        chats=chats,
        runner=JobRunner(jobs),
        library=LibraryService(settings, blob, books),
        indexing=IndexingService(settings, db, runs, content, search),
        search=search,
        chat=ChatService(settings, db, search, books, runs),
    )
