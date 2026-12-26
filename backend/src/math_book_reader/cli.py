import argparse
import asyncio
import sys
from collections.abc import Awaitable, Callable
from datetime import datetime

import psycopg
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict, make_conninfo
lazy import uvicorn

from math_book_reader.config import Settings, setup_logging
from math_book_reader.container import Container, build_container
from math_book_reader.domain import SearchFilters


def reset_database(settings: Settings) -> None:
    info = conninfo_to_dict(settings.database_url)
    name = info["dbname"]
    admin = make_conninfo(settings.database_url, dbname="postgres")
    with psycopg.connect(admin, autocommit=True) as conn:
        conn.execute(
            "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE datname = %s AND pid <> pg_backend_pid()",
            (name,),
        )
        conn.execute(sql.SQL("DROP DATABASE IF EXISTS {}").format(sql.Identifier(name)))
        # template0 sidesteps the collation-version check that template1 fails after glibc upgrades.
        conn.execute(sql.SQL("CREATE DATABASE {} TEMPLATE template0").format(sql.Identifier(name)))
    with psycopg.connect(settings.database_url, autocommit=True) as conn:
        conn.execute(settings.schema_path.read_text())
    print(f"database {name!r} recreated from {settings.schema_path}")


def run_with_container(settings: Settings, fn: Callable[[Container], Awaitable[None]]) -> None:
    async def main() -> None:
        container = await build_container(settings)
        try:
            await fn(container)
        finally:
            await container.close()

    asyncio.run(main())


async def print_progress(done: int, total: int, detail: str) -> None:
    print(f"  [{done}/{total}] {detail}", file=sys.stderr)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="math-book-reader")
    parser.add_argument("--log-level", default=None)
    sub = parser.add_subparsers(dest="group", required=True)

    db = sub.add_parser("db").add_subparsers(dest="cmd", required=True)
    reset = db.add_parser("reset", help="drop and recreate the database from db/schema.sql")
    reset.add_argument("--yes", action="store_true")

    lib = sub.add_parser("library").add_subparsers(dest="cmd", required=True)
    lib.add_parser("scan", help="register PDFs found in blob storage")
    process = lib.add_parser("process", help="extract TOC and text for pending books")
    process.add_argument("--book-id", type=int, action="append")
    lib.add_parser("status")

    idx = sub.add_parser("index").add_subparsers(dest="cmd", required=True)
    for cmd in ("embed", "promote"):
        p = idx.add_parser(cmd)
        p.add_argument("--experiment", required=True)
    idx.add_parser("status")

    search = sub.add_parser("search")
    search.add_argument("query")
    search.add_argument("-k", type=int, default=5)
    search.add_argument("--book-id", type=int, action="append")
    search.add_argument("--level", type=int, action="append")

    chat = sub.add_parser("chat")
    chat.add_argument("--session", default=None)
    chat.add_argument("--once", default=None)

    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--reload", action="store_true")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    settings = Settings()
    setup_logging(args.log_level or settings.log_level)

    match (args.group, getattr(args, "cmd", None)):
        case ("db", "reset"):
            if not args.yes:
                sys.exit("refusing to drop the database without --yes")
            reset_database(settings)
        case ("library", "scan"):
            run_with_container(settings, lambda c: _scan(c))
        case ("library", "process"):
            run_with_container(settings, lambda c: _process(c, args.book_id))
        case ("library", "status"):
            run_with_container(settings, _library_status)
        case ("index", "embed"):
            run_with_container(settings, lambda c: _embed(c, args.experiment))
        case ("index", "promote"):
            run_with_container(settings, lambda c: _promote(c, args.experiment))
        case ("index", "status"):
            run_with_container(settings, _index_status)
        case ("search", _):
            run_with_container(settings, lambda c: _search(c, args))
        case ("chat", _):
            run_with_container(settings, lambda c: _chat(c, args))
        case ("serve", _):
            uvicorn.run("math_book_reader.api.app:app", host=args.host, port=args.port, reload=args.reload)


async def _scan(c: Container) -> None:
    print(await c.library.scan())


async def _process(c: Container, book_ids: list[int] | None) -> None:
    print(await c.library.process_pending(print_progress, book_ids))


async def _library_status(c: Container) -> None:
    for book in await c.books.list(await c.runs.live_experiment()):
        print(
            f"{book.id:>3}  {book.segmentation_status:<10} toc={book.toc_status:<9} "
            f"{book.headings_located}/{book.toc_entry_count}  index={book.index_status or '-':<10} {book.title}"
        )


async def _embed(c: Container, experiment: str) -> None:
    print(await c.indexing.embed(experiment, print_progress))


async def _promote(c: Container, experiment: str) -> None:
    await c.indexing.promote(experiment)
    print(f"live experiment: {experiment}")


async def _index_status(c: Container) -> None:
    print(f"live: {await c.runs.live_experiment()}")
    for exp in await c.indexing.experiments():
        print(f"  {exp['name']}: {exp['runs']}")


async def _search(c: Container, args: argparse.Namespace) -> None:
    hits = await c.search.search(args.query, args.k, SearchFilters(book_ids=args.book_id, levels=args.level))
    for i, h in enumerate(hits, 1):
        print(f"[{i}] {h.score:.3f}  {h.book_title} — {h.heading_path} (pp. {h.page_start}-{h.page_end})")
        print(f"    {h.text[:160].strip()!r}")


async def _chat(c: Container, args: argparse.Namespace) -> None:
    session = args.session or f"chat-{datetime.now():%Y%m%d-%H%M%S}"

    async def turn(text: str) -> None:
        async for event in c.chat.stream(session, text):
            match event["type"]:
                case "delta":
                    print(event["text"], end="", flush=True)
                case "tool_call":
                    print(f"\n[tool: {event['name']}]", flush=True)
                case "error":
                    print(f"\n[error: {event['message']}]", file=sys.stderr)
        print()

    if args.once:
        await turn(args.once)
        return
    loop = asyncio.get_running_loop()
    while True:
        line = (await loop.run_in_executor(None, input, "you> ")).strip()
        if line in {"exit", "quit"}:
            return
        if line:
            await turn(line)


if __name__ == "__main__":
    main()
