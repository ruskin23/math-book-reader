import tomllib
from pathlib import Path

from math_book_reader.domain import ExperimentConfig


def list_experiments(experiments_dir: Path) -> list[str]:
    return sorted(p.stem for p in experiments_dir.glob("*.toml"))


def load_experiment(name: str, experiments_dir: Path) -> ExperimentConfig:
    path = experiments_dir / f"{name}.toml"
    if not path.is_file():
        raise FileNotFoundError(f"experiment not found: {name}")
    with path.open("rb") as f:
        raw = tomllib.load(f)
    if raw.get("name") != name:
        raise ValueError(f"{path.name}: 'name' must be {name!r}, got {raw.get('name')!r}")
    return ExperimentConfig.model_validate(raw)
