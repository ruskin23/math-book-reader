# Backend

Python 3.15, package `math_book_reader` under `src/math_book_reader/`, managed with uv. FastAPI for the
HTTP API.

## Commands
- `uv sync --extra dev`: install
- `uv run pytest`: tests
- `uv run ruff check . && uv run ruff format .`: lint and format
- `uv run math-book-reader --help`: CLI
- `uv run math-book-reader serve`: API server on :8000

## Structure and dependency rule
```
config.py  container.py  cli.py
domain/       models only, no I/O
ports/        Protocols for things meant to be swapped
adapters/     implementations of ports and the registry that builds them
extraction/   PDF to TOC, pages and headings; no database access
db/           connection pool and repositories (plain SQL via psycopg)
services/     use cases: library, indexing, search, chat, jobs
api/          FastAPI app and routers
```
`api` and `cli` call `services`. `services` use `ports`, `db` and `extraction`.
`adapters` implement `ports`. Nothing imports upward. `container.py` is the
only place that wires concrete implementations together.

## Rules
- Swappable seams are `BlobStore`, `Embedder`, `Chunker`, `VectorStore` and
  `Retriever`. Postgres is not abstracted.
- Books reference files by `blob_key`, never by filesystem path.
- Routers stay thin: parse input, call a service, return a response model.
- Use `lazy import` for heavy libraries (`sentence_transformers`, `torch`) so
  commands that do not need them start fast.
- Long work runs as a background job and records progress in `jobs`.
- Settings are read only in `config.py`, through `pydantic-settings`.
- No ORM. Write explicit SQL.

## Docs
- `docs/guidelines.md`: Python style, typing, errors, comments, testing
- `docs/architecture.md`: modules, ports and adapters, adding an adapter
- `docs/data-model.md`: tables, TOC health fields, vector metadata
- `docs/api.md`: endpoints
- `docs/extraction.md`: TOC detection and heading matching
