# Data model

Defined in `db/schema.sql`. Reset the database to change it.

## Tables
- `books`: one row per PDF. Identity is `file_hash` (SHA-256). Holds `blob_key`,
  extraction status, and TOC health.
- `pages`: page text per book.
- `toc`: the PDF's table of contents. `parent_id` forms the hierarchy.
- `extractions`: one row per located heading with its text, level, and page and
  line range. `toc_id` links to the TOC entry.
- `embedding_runs`: per experiment and book, the embedding status and chunk count.
- `embeddings_<experiment>`: created by the pgvector adapter, one table per
  experiment.
- `app_state`: key/value; `live_experiment` names the experiment serving search.
- `jobs`: background job status and progress.
- `chat_sessions`, `chat_messages`: conversation history as Agents SDK items.

## Book status fields
- `segmentation_status`: `pending`, `processing`, `processed`, `failed`.
- `toc_status`:
  - `unknown`: not processed yet
  - `embedded`: the PDF has a TOC and at least one heading was located
  - `unmatched`: the PDF has a TOC but no heading could be located
  - `none`: the PDF has no TOC
- `toc_entry_count`, `headings_located`: coverage is
  `headings_located / toc_entry_count`.

## Vector table columns
`book_id`, `extraction_id`, `toc_id`, `sub_index`, `heading`, `heading_path`
(for example `Groups > Subgroups`), `level`, `page_start`, `page_end`, `text`,
`embedding`. Metadata is stored as columns so filters are plain `WHERE`
clauses and rows join back to `books` and `toc`. `text` is the embedded string:
heading path, a blank line, then the section body.

## Relationships
`books` 1-n `toc`, `extractions`, `pages`, `embedding_runs`. `extractions` n-1
`toc` (set null on delete). Deleting a book cascades everywhere.
