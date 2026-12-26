import pytest

from math_book_reader.adapters.blob.local import LocalBlobStore
from math_book_reader.adapters.stores.pgvector import table_name
from math_book_reader.config import Settings
from math_book_reader.db.content import _heading_path
from math_book_reader.domain import RetrievalResult, TocNode
from math_book_reader.services.chat import format_hits


def hit(**over) -> RetrievalResult:
    base = dict(
        chunk_id=1,
        score=0.42,
        text="A set is a collection.",
        book_id=7,
        book_title="Foundations",
        extraction_id=3,
        toc_id=3,
        heading="Sets",
        heading_path="Basics > Sets",
        level=2,
        page_start=12,
        page_end=12,
    )
    return RetrievalResult(**{**base, **over})


def test_format_hits_empty():
    assert format_hits([]) == "(no results)"


def test_format_hits_single_page_and_range():
    assert "Foundations — Basics > Sets (p. 12)" in format_hits([hit()])
    assert "(pp. 12-14)" in format_hits([hit(page_end=14)])


def test_heading_path_walks_parents():
    nodes = {
        1: TocNode(id=1, book_id=1, level=1, title="Groups", page_number=1, parent_id=None),
        2: TocNode(id=2, book_id=1, level=2, title="Subgroups", page_number=2, parent_id=1),
    }
    assert _heading_path({"toc_id": 2, "heading": "Subgroups"}, nodes) == "Groups > Subgroups"
    assert _heading_path({"toc_id": None, "heading": "Orphan"}, nodes) == "Orphan"


def test_table_name_rejects_unsafe_names():
    assert table_name("Baseline_2") == "embeddings_baseline_2"
    with pytest.raises(ValueError):
        table_name("x; drop table books")


def test_local_blob_store_roundtrip_and_escape(tmp_path):
    store = LocalBlobStore(tmp_path)
    store.put("a/b.pdf", b"data")
    assert store.exists("a/b.pdf")
    assert list(store.keys()) == ["a/b.pdf"]
    assert store.read_bytes("a/b.pdf") == b"data"
    with pytest.raises(ValueError):
        store.read_bytes("../outside")


def test_settings_defaults(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for var in ("MATH_BOOK_READER_DATABASE_URL", "MATH_BOOK_READER_CHAT_MODEL", "OPENROUTER_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    s = Settings(_env_file=None)
    assert s.database_url == "postgresql://localhost/math_book_reader"
    assert s.blob_backend == "local"
    assert s.max_k == 25
