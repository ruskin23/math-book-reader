from pathlib import Path

import pytest

from math_book_reader.config import REPO_ROOT

SAMPLE_PDF = REPO_ROOT / "data" / "blobs" / "foundations-of-mathematics.pdf"


@pytest.fixture(scope="session")
def sample_pdf() -> Path:
    if not SAMPLE_PDF.is_file():
        pytest.skip(f"sample PDF missing: {SAMPLE_PDF}")
    return SAMPLE_PDF
