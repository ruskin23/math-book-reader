# math-book-reader

Turns open-source textbook PDFs into a structured, searchable library: the
table-of-contents hierarchy, the text under each heading, a vector index of
heading plus text, and a chat agent on top. Everything runs locally; online
services plug in later through backend abstractions.

## Layout
- `backend/`: Python package `math_book_reader` (extraction, indexing, search, chat, HTTP API, CLI)
- `frontend/`: React + TypeScript web app
- `db/schema.sql`: the single database schema
- `data/blobs/`: source PDFs (git-ignored)
- `docs/`: setup and system-wide architecture

Read `backend/AGENTS.md` or `frontend/AGENTS.md` before working in either.

## Documentation rules
- Docs describe the current state only. When something changes, edit the doc
  in place.
- No changelogs, ADRs, decision logs, migration notes or "previously" text,
  in docs or in code comments.
- `docs/`, `backend/docs/` and `frontend/docs/` are the source of truth for
  their areas. If code and docs disagree, fix whichever is wrong in the same
  change.

## Code rules
- Comments follow the language's convention and explain why, not what.
  Docstrings only where they add something the signature does not.
- Abstract only what is meant to be swapped for an online service. No
  speculative abstractions.
- The schema changes by editing `db/schema.sql` and running `math-book-reader db reset`.
  There are no migrations.

## Docs index
- `docs/setup.md`: install and run everything locally
- `docs/architecture.md`: components, data flow, API contract overview
