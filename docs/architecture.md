# Architecture

```
PDFs in blob storage
   │  math-book-reader library scan      → books (pending), keyed by SHA-256
   ▼
   │  math-book-reader library process   → pages, toc, extractions, TOC health on books
   ▼
   │  math-book-reader index embed       → embeddings_<experiment> (heading path + text, metadata columns)
   ▼
   │  math-book-reader index promote     → app_state.live_experiment
   ▼
search / chat  →  cited passages
```

## Components
- **Frontend** (`frontend/`): React single-page app. Talks to the backend over
  HTTP only. Catalog of books with extraction state, book viewer (TOC tree,
  extracted text, source PDF), search, chat, index management.
- **API** (`backend/src/math_book_reader/api/`): FastAPI under `/api`. Thin routers over
  services. Long jobs (processing, embedding) run as background tasks with
  progress in the `jobs` table; the frontend polls.
- **Services** (`math_book_reader/services/`): library (scan, extract), indexing, search,
  chat. The CLI and the API call the same services.
- **Ports and adapters** (`math_book_reader/ports/`, `math_book_reader/adapters/`): the seams meant to
  be replaced by online services: blob storage, embedder, chunker, vector
  store, retriever.
- **Database**: one Postgres database with pgvector. Schema in `db/schema.sql`.

## Local now, online later
Everything local is behind a port:

| Concern | Local | Replace with |
|---------|-------|--------------|
| Source files | `LocalBlobStore` (disk) | S3-style blob store |
| Embeddings | sentence-transformers | hosted embedding API |
| Vector search | pgvector | hosted vector database |
| LLM | OpenRouter (already remote) | any OpenAI-compatible endpoint |
| Frontend to backend | Vite proxy on localhost | `VITE_API_BASE_URL` |

Postgres is accessed directly through repositories and is not abstracted.

## Experiments
An experiment is a TOML file in `backend/experiments/` choosing an embedder,
chunker, store and retriever. Each experiment owns a vector table
`embeddings_<name>`. Many can exist side by side; exactly one is live and
serves search and chat. Embedding and promoting are separate steps.

## API overview
Resources under `/api`: `books`, `library`, `experiments`, `jobs`, `search`,
`chat`. See `backend/docs/api.md` for the endpoint list. The frontend's TypeScript
types are generated from the backend's OpenAPI schema.
