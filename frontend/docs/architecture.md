# Frontend architecture

## Data flow
```
component → hook (src/api/hooks.ts) → client (src/api/client.ts) → /api/...
                         ↑ TanStack Query cache
```
`config/api.ts` holds the base URL (`VITE_API_BASE_URL`, default `/api`) and the
endpoint map. In development the Vite server proxies `/api` to the backend
(`MATH_BOOK_READER_API_URL`, default `http://localhost:8000`).

Types come from `src/api/schema.d.ts`, generated from the backend's OpenAPI
schema by `npm run gen:api`, and are re-exported with friendly names in
`src/api/types.ts`. Types for endpoints that return untyped JSON (experiments,
chat) are written by hand in `types.ts`.

## Routing
`App.tsx` defines routes inside `AppShell` (sidebar plus outlet):

| Path | Feature |
|------|---------|
| `/` | catalog |
| `/books/:id?extraction=ID` | book viewer |
| `/search` | search |
| `/chat` | chat |
| `/index` | experiments and jobs |

## Features
- **catalog**: summary tiles, filters, sortable table of books with TOC state,
  coverage, extraction and index status; scan and process actions.
- **book**: TOC tree, extracted text of the selected heading, and the source
  PDF in the browser's PDF viewer opened at the heading's page. Headings that
  were not located are marked missing.
- **search**: query plus book and heading-level filters against the live
  experiment; results link into the book viewer.
- **chat**: sessions list and streaming conversation. The stream is read with
  `fetch` and parsed as server-sent events.
- **index**: experiments with embed and make-live actions, and recent jobs.

## Jobs
Long backend work returns a `Job`. `useJobs` polls while any job is running;
books, summary and experiments queries refetch on the same condition, so the
catalog updates as processing proceeds. The sidebar shows the running job.
