import logging
from collections.abc import AsyncIterator

from agents import Agent, OpenAIChatCompletionsModel, Runner, function_tool, set_tracing_disabled
from openai import AsyncOpenAI
from openai.types.responses import ResponseTextDeltaEvent

from math_book_reader.config import Settings
from math_book_reader.db import BooksRepo, Database, PostgresSession, RunsRepo
from math_book_reader.domain import RetrievalResult, SearchFilters

from .search import SearchService

logger = logging.getLogger(__name__)

INSTRUCTIONS = """\
You are a research assistant for math-book-reader, a library of textbooks indexed
by section. Answer the user's questions using the `search_books` tool and
cite sources precisely.

- For any factual question about the books, call `search_books` before
  answering. Do not rely on prior knowledge for content that should come from the books.
- Use `list_indexed_books` when the user asks what is available or you need a
  book_id to scope a search.
- Cite inline as (<book title>, <heading path>, pp. X-Y). Cite each passage a claim rests on.
- If nothing relevant is found, say so plainly. Do not fabricate.
- Keep answers focused. Quote short spans when exact wording matters.
"""


def format_hits(hits: list[RetrievalResult]) -> str:
    if not hits:
        return "(no results)"
    blocks = []
    for i, h in enumerate(hits, 1):
        pages = f"pp. {h.page_start}-{h.page_end}" if h.page_start != h.page_end else f"p. {h.page_start}"
        blocks.append(
            f"[{i}] {h.book_title} — {h.heading_path} ({pages}) | score={h.score:.3f}\n{h.text.strip()}"
        )
    return "\n\n".join(blocks)


class ChatService:
    def __init__(
        self,
        settings: Settings,
        db: Database,
        search: SearchService,
        books: BooksRepo,
        runs: RunsRepo,
    ) -> None:
        self._settings = settings
        self._db = db
        self._search = search
        self._books = books
        self._runs = runs
        self._agent: Agent | None = None

    def _build_agent(self) -> Agent:
        search, books, runs, settings = self._search, self._books, self._runs, self._settings

        @function_tool
        async def search_books(
            query: str,
            k: int = 8,
            book_ids: list[int] | None = None,
            levels: list[int] | None = None,
        ) -> str:
            """Search the textbook library for passages relevant to `query`.

            Args:
                query: Natural-language search query.
                k: Number of passages to return (1-25).
                book_ids: Restrict the search to these book ids.
                levels: Restrict to heading levels (1 = chapter, 2 = section, 3 = subsection).

            Returns:
                Numbered passages with book title, heading path, page range and score.
            """
            hits = await search.search(query, k, SearchFilters(book_ids=book_ids, levels=levels))
            return format_hits(hits)

        @function_tool
        async def list_indexed_books() -> str:
            """List the books currently searchable, with their ids, titles and page counts."""
            live = await runs.live_experiment()
            books_list = [b for b in await books.list(live) if b.index_status == "processed"]
            if not books_list:
                return "(no books indexed)"
            return "\n".join(f"{b.id}: {b.title} ({b.total_pages} pages)" for b in books_list)

        set_tracing_disabled(True)
        client = AsyncOpenAI(api_key=settings.openrouter_api_key, base_url=settings.openrouter_base_url)
        return Agent(
            name="MathBookReaderAgent",
            instructions=INSTRUCTIONS,
            model=OpenAIChatCompletionsModel(model=settings.chat_model, openai_client=client),
            tools=[search_books, list_indexed_books],
        )

    async def stream(self, session_id: str, text: str) -> AsyncIterator[dict]:
        if not self._settings.openrouter_api_key:
            yield {"type": "error", "message": "OPENROUTER_API_KEY is not set"}
            return
        if self._agent is None:
            self._agent = self._build_agent()
        session = PostgresSession(session_id, self._db)
        try:
            result = Runner.run_streamed(self._agent, input=text, session=session)
            async for event in result.stream_events():
                if event.type == "raw_response_event" and isinstance(event.data, ResponseTextDeltaEvent):
                    yield {"type": "delta", "text": event.data.delta}
                elif event.type == "run_item_stream_event":
                    if event.name == "tool_called":
                        yield {"type": "tool_call", "name": getattr(event.item.raw_item, "name", "?")}
                    elif event.name == "tool_output":
                        output = getattr(event.item, "output", "")
                        yield {"type": "tool_output", "output": str(output)[:4000]}
            yield {"type": "done"}
        except Exception as exc:
            logger.exception("chat turn failed")
            yield {"type": "error", "message": str(exc)}
