# Backend architecture

## Wiring
`container.py` builds a `Container` holding settings, the database pool, the
blob store, repositories and services. The API creates one in its lifespan; the
CLI creates one per command. Nothing else constructs services.

## Ports and adapters
Ports (`math_book_reader/ports/__init__.py`):

| Port | Purpose | Implementation |
|------|---------|----------------|
| `BlobStore` | keyed binary storage for source files | `adapters/blob/local.py` |
| `Embedder` | text to vectors, documents and queries | `adapters/embedders/sentence_transformer.py` |
| `Chunker` | extraction rows to embeddable chunks | `adapters/chunkers/one_per_extraction.py` |
| `VectorStore` | persist and search embedded chunks | `adapters/stores/pgvector.py` |
| `Retriever` | query string to ranked hits | `adapters/retrievers/dense.py` |

The blob store is chosen by `MATH_BOOK_READER_BLOB_BACKEND` in `adapters/blob/__init__.py`.
Embedder, chunker, store and retriever are chosen per experiment by the `type`
field in its TOML and built by `adapters/registry.py`.

### Adding an adapter
1. Implement the port in a new file under `adapters/<axis>/`.
2. Add a `lazy from` import and a `type` branch in `adapters/registry.py` (or in
   `adapters/blob/__init__.py` for blob stores).
3. Reference the new `type` from an experiment TOML.
4. Add its dependencies to `pyproject.toml`.

## Services
- `LibraryService`: `scan` registers PDFs by SHA-256; `process_book` runs
  extraction and saves the result; `process_pending` loops over pending books.
- `IndexingService`: `embed` chunks, embeds and upserts per book, recording an
  `embedding_runs` row; `promote` sets the live experiment.
- `SearchService`: caches the live experiment's retriever; `search` applies
  `SearchFilters` (book ids, heading levels).
- `ChatService`: an OpenAI Agents SDK agent with two tools
  (`search_books`, `list_indexed_books`); history is stored by
  `PostgresSession`.
- `JobRunner`: starts background work, records progress in `jobs`, allows one
  running job per kind.

## Experiments
Experiment config lives in `backend/experiments/<name>.toml`; the file name
must equal the `name` field. Re-embedding a book deletes its previous chunks
for that experiment first. Reprocessing a book deletes its extractions, which
cascades to every experiment's vectors and clears its `embedding_runs`.

## Startup
The container resets books left `processing` to `pending` and marks jobs left
`running` as failed.
