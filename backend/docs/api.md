# HTTP API

All paths are under `/api`. Interactive docs at `/docs`; the OpenAPI schema at
`/openapi.json`.

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/health` | liveness |
| GET | `/books` | every book with extraction, TOC and index state |
| GET | `/books/{id}` | one book |
| GET | `/books/{id}/toc` | TOC nodes; `extraction_id` is null when a heading was not located |
| GET | `/books/{id}/extractions` | extraction summaries (no text) |
| GET | `/books/{id}/pdf` | the source PDF |
| GET | `/extractions/{id}` | one extraction with its text |
| GET | `/library/summary` | counts by extraction and TOC status, live experiment |
| POST | `/library/scan` | register PDFs from blob storage (synchronous) |
| POST | `/library/process` | job: process pending books |
| POST | `/library/books/{id}/process` | job: reprocess one book |
| GET | `/experiments` | experiments with run counts and live flag |
| POST | `/experiments/{name}/embed` | job: embed books lacking a run |
| POST | `/experiments/{name}/promote` | make the experiment live |
| GET | `/jobs`, `/jobs/{id}` | job status and progress |
| POST | `/search` | `{query, k, book_ids, levels}` against the live experiment |
| GET | `/chat/sessions` | sessions with a title |
| GET | `/chat/sessions/{id}/messages` | display messages |
| DELETE | `/chat/sessions/{id}` | delete a session |
| POST | `/chat/stream` | `{session_id, text}`; server-sent events |

## Conventions
- Starting a job returns the `Job` row; poll `/jobs/{id}`. A second job of the
  same kind while one runs gives `409`.
- `/search` returns `409` when no experiment is live.
- Chat events are `data: {json}` frames: `delta`, `tool_call`, `tool_output`,
  `done`, `error`.
