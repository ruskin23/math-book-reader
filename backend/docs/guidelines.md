# Backend guidelines

## Language and tooling
- Python 3.15. Use modern syntax: `match`, `X | Y` unions, `lazy import`,
  `itertools.batched`.
- uv manages dependencies; `pyproject.toml` and `uv.lock` are the source of
  truth. No `requirements.txt`.
- ruff formats and lints (line length 110). `ruff check` and `ruff format` must
  pass.

## Types and models
- Annotate all function signatures. Public models are pydantic.
- Models that cross the API inherit `math_book_reader.domain.Schema`, so fields with
  defaults are still marked required in the OpenAPI schema.
- Use `Protocol` for ports. Do not create base classes for adapters.

## Database
- `psycopg` v3, async, through `math_book_reader.db.Database`. Explicit SQL in
  repositories under `math_book_reader/db/`. No SQL outside `db/` and the pgvector adapter.
- A repository method that changes several tables does so in one transaction
  (one `db.connection()` block).
- Experiment names reach DDL as table names; they are validated against
  `[a-z0-9_]+` before use.

## Errors and logging
- Raise specific exceptions. Catch broad `Exception` only to record a failure
  (mark a book or run `failed`, fail a job) and continue.
- Library code logs through `logging.getLogger(__name__)`. `print` is for CLI
  output only.
- Routers translate domain exceptions into `HTTPException` with `from None`.

## Comments
- Default to none. Write a comment when the reason is not obvious: a hidden
  invariant, a workaround, a surprising constraint.
- Docstrings follow PEP 257 and are one line, only where they add information
  the signature does not. Tool docstrings in `services/chat.py` are the
  exception: the LLM reads them as the tool description.
- No comments describing what the code does, no task references, no TODOs.

## Concurrency
- CPU-bound work (PDF extraction, embedding) runs in `asyncio.to_thread`.
- One heavy job per kind at a time; `JobRunner` rejects a second start.

## Testing
- pytest. Tests live in `backend/tests/`.
- Prefer real inputs over mocks: the sample PDF in `data/blobs/` and the real
  local Postgres. Tests that need either skip themselves when it is missing.
