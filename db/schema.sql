-- Single source of truth for the database. Applied by `math-book-reader db reset`, which
-- drops and recreates the whole database. Per-experiment vector tables
-- (embeddings_<experiment>) are created by the vector store adapter.

CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE books (
    id                  SERIAL PRIMARY KEY,
    title               TEXT NOT NULL,
    authors             TEXT[],
    total_pages         INT,

    file_hash           TEXT NOT NULL UNIQUE,
    blob_key            TEXT NOT NULL,
    file_name           TEXT NOT NULL,
    file_size           BIGINT NOT NULL,

    segmentation_status TEXT NOT NULL DEFAULT 'pending'
        CHECK (segmentation_status IN ('pending', 'processing', 'processed', 'failed')),
    segmentation_error  TEXT,

    -- unknown: not processed yet; embedded: PDF has a TOC and headings were located;
    -- unmatched: PDF has a TOC but no heading could be located; none: PDF has no TOC.
    toc_status          TEXT NOT NULL DEFAULT 'unknown'
        CHECK (toc_status IN ('unknown', 'embedded', 'unmatched', 'none')),
    toc_entry_count     INT NOT NULL DEFAULT 0,
    headings_located    INT NOT NULL DEFAULT 0,

    discovered_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    segmented_at        TIMESTAMPTZ
);

CREATE INDEX idx_books_segmentation_status ON books(segmentation_status);
CREATE INDEX idx_books_toc_status ON books(toc_status);

CREATE TABLE pages (
    id          SERIAL PRIMARY KEY,
    book_id     INT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    page_number INT NOT NULL,
    content     TEXT,
    total_lines INT,
    UNIQUE (book_id, page_number)
);

CREATE TABLE toc (
    id          SERIAL PRIMARY KEY,
    book_id     INT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    level       INT NOT NULL,
    title       TEXT NOT NULL,
    page_number INT,
    parent_id   INT REFERENCES toc(id) ON DELETE CASCADE
);

CREATE INDEX idx_toc_book ON toc(book_id);

CREATE TABLE extractions (
    id          SERIAL PRIMARY KEY,
    book_id     INT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    toc_id      INT REFERENCES toc(id) ON DELETE SET NULL,
    heading     TEXT NOT NULL,
    content     TEXT,
    level       INT NOT NULL,
    page_start  INT NOT NULL,
    page_end    INT NOT NULL,
    line_start  INT NOT NULL,
    line_end    INT NOT NULL
);

CREATE INDEX idx_extractions_book ON extractions(book_id);
CREATE INDEX idx_extractions_toc ON extractions(toc_id);

CREATE TABLE embedding_runs (
    experiment   TEXT NOT NULL,
    book_id      INT  NOT NULL REFERENCES books(id) ON DELETE CASCADE,
    status       TEXT NOT NULL DEFAULT 'pending'
        CHECK (status IN ('pending', 'processing', 'processed', 'failed')),
    embedder     TEXT NOT NULL,
    chunker      TEXT NOT NULL,
    store        TEXT NOT NULL,
    chunk_count  INT,
    started_at   TIMESTAMPTZ,
    finished_at  TIMESTAMPTZ,
    error        TEXT,
    PRIMARY KEY (experiment, book_id)
);

-- Key/value application state. `live_experiment` names the experiment that
-- serves search and chat.
CREATE TABLE app_state (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE jobs (
    id          SERIAL PRIMARY KEY,
    kind        TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'running'
        CHECK (status IN ('running', 'done', 'failed')),
    detail      TEXT,
    total       INT NOT NULL DEFAULT 0,
    done        INT NOT NULL DEFAULT 0,
    error       TEXT,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at TIMESTAMPTZ
);

CREATE TABLE chat_sessions (
    session_id  TEXT PRIMARY KEY,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE chat_messages (
    id            BIGSERIAL PRIMARY KEY,
    session_id    TEXT NOT NULL REFERENCES chat_sessions(session_id) ON DELETE CASCADE,
    message_data  JSONB NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX idx_chat_messages_session ON chat_messages(session_id, id);
