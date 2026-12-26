# math-book-reader

A local library for open-source textbooks. Drop in PDFs and it extracts each
book's table-of-contents hierarchy and the text under every heading, shows how
well that worked, indexes heading plus text for semantic search, and lets you
chat with the books.

- **Catalog**: every book with its TOC state, heading coverage, extraction and
  index status.
- **Book viewer**: TOC tree, extracted text, and the source PDF side by side.
- **Search**: semantic search with book and heading-level filters.
- **Chat**: an agent that answers from the indexed books with citations.

## Quick start

```bash
cd backend && uv sync --extra dev && uv run math-book-reader db reset --yes
cp /path/to/textbooks/*.pdf ../data/blobs/
uv run math-book-reader library scan
uv run math-book-reader library process
uv run math-book-reader index embed --experiment baseline
uv run math-book-reader index promote --experiment baseline
uv run math-book-reader serve                  # API on :8000

cd ../frontend && npm install && npm run dev   # UI on :5173
```

Full setup (Postgres + pgvector, environment, commands) is in
[docs/setup.md](docs/setup.md). Architecture is in
[docs/architecture.md](docs/architecture.md).

Chat uses an [OpenRouter](https://openrouter.ai/) API key (`OPENROUTER_API_KEY`
in `backend/.env`). Everything else runs locally.
