import psycopg
import pytest
from fastapi.testclient import TestClient

from math_book_reader.api.app import create_app
from math_book_reader.config import Settings


@pytest.fixture(scope="module")
def client():
    try:
        psycopg.connect(Settings().database_url, connect_timeout=2).close()
    except psycopg.OperationalError:
        pytest.skip("database not available")
    with TestClient(create_app()) as c:
        yield c


def test_health(client):
    assert client.get("/api/health").json() == {"status": "ok"}


def test_books_and_summary_shapes(client):
    books = client.get("/api/books").json()
    assert isinstance(books, list)
    summary = client.get("/api/library/summary").json()
    assert set(summary) == {"segmentation", "toc", "live_experiment"}
    for b in books:
        assert {"id", "title", "toc_status", "toc_entry_count", "headings_located"} <= set(b)


def test_unknown_resources_404(client):
    assert client.get("/api/books/999999").status_code == 404
    assert client.get("/api/extractions/999999").status_code == 404
    assert client.get("/api/jobs/999999").status_code == 404
