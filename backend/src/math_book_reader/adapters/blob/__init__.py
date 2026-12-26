from math_book_reader.config import Settings
from math_book_reader.ports import BlobStore

from .local import LocalBlobStore


def create_blob_store(settings: Settings) -> BlobStore:
    if settings.blob_backend == "local":
        return LocalBlobStore(settings.blob_root)
    raise ValueError(f"unknown blob backend: {settings.blob_backend!r}")
