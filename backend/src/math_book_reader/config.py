import logging
import sys
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
BACKEND_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MATH_BOOK_READER_",
        env_file=BACKEND_ROOT / ".env",
        extra="ignore",
        populate_by_name=True,
    )

    database_url: str = "postgresql://localhost/math_book_reader"
    schema_path: Path = REPO_ROOT / "db" / "schema.sql"
    experiments_dir: Path = BACKEND_ROOT / "experiments"
    log_level: str = "INFO"

    blob_backend: str = "local"
    blob_root: Path = REPO_ROOT / "data" / "blobs"

    heading_model: str = "all-MiniLM-L6-v2"
    max_toc_depth: int = 3
    min_heading_confidence: float = 0.6
    search_adjacent_pages: bool = True
    header_zone_ratio: float = 0.08
    footer_zone_ratio: float = 0.10
    min_repetition_ratio: float = 0.5
    header_footer_sample_pages: int = 20

    chat_model: str = "moonshotai/kimi-k2.6"
    openrouter_api_key: str = Field(default="", validation_alias="OPENROUTER_API_KEY")
    openrouter_base_url: str = Field(
        default="https://openrouter.ai/api/v1", validation_alias="OPENROUTER_BASE_URL"
    )
    default_k: int = 8
    max_k: int = 25

    cors_origins: list[str] = ["http://localhost:5173"]


def setup_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.StreamHandler(sys.stderr)],
    )
    for noisy in ("httpx", "httpx2", "httpcore", "huggingface_hub", "sentence_transformers"):
        logging.getLogger(noisy).setLevel(logging.WARNING)
