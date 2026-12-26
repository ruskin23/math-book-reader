# Local setup

Requirements: Postgres with the `pgvector` extension, `uv`, Node 22+.

## 1. Postgres and pgvector

| OS | pgvector |
|----|----------|
| Arch | `yay -S pgvector`, then restart `postgresql` |
| Debian / Ubuntu | `sudo apt install postgresql-<version>-pgvector` |
| macOS | `brew install pgvector` |
| Docker | image `pgvector/pgvector:pg16` |

The database defaults to `postgresql://localhost/math_book_reader`. Override it with
`MATH_BOOK_READER_DATABASE_URL`.

## 2. Backend

```bash
cd backend
uv sync --extra dev
cp .env.example .env        # set OPENROUTER_API_KEY to use chat
uv run math-book-reader db reset --yes  # creates the database and applies db/schema.sql
```

`math-book-reader db reset` drops and recreates the database, so it is also how the schema
is changed. It creates the database from `template0`, which avoids Postgres
collation-version errors after a glibc upgrade.

## 3. Add books and process them

Put PDFs in `data/blobs/` (the blob root; override with `MATH_BOOK_READER_BLOB_ROOT`).

```bash
uv run math-book-reader library scan                       # register PDFs by content hash
uv run math-book-reader library process                    # extract TOC and text
uv run math-book-reader index embed --experiment baseline  # embed heading + text
uv run math-book-reader index promote --experiment baseline
uv run math-book-reader search "what is a normal subgroup"
```

## 4. Run the app

```bash
cd backend && uv run math-book-reader serve        # API on :8000
cd frontend && npm install && npm run dev   # UI on :5173
```

The frontend dev server proxies `/api` to `http://localhost:8000`. Set
`MATH_BOOK_READER_API_URL` to point it elsewhere, or `VITE_API_BASE_URL` to make the built
app call an absolute URL.

## Everyday commands

| Task | Command |
|------|---------|
| Backend tests | `cd backend && uv run pytest` |
| Backend lint and format | `cd backend && uv run ruff check . && uv run ruff format .` |
| Frontend checks | `cd frontend && npm run lint` |
| Regenerate frontend API types | `cd frontend && npm run gen:api` (API must be running) |
| Wipe and rebuild the database | `cd backend && uv run math-book-reader db reset --yes` |
