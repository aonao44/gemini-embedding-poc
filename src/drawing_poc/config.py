from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
CHROMA_DIR = DATA_DIR / "chroma"
UPLOADS_DIR = DATA_DIR / "uploads"


def resolve_seed_dir() -> Path:
    candidates = [
        ROOT_DIR / "サンプルデータ_図面",
        ROOT_DIR / "工業図面_トリム・シール部品",
        ROOT_DIR / "rubber_drawings",
    ]
    for candidate in candidates:
        if candidate.exists() and candidate.is_dir():
            return candidate
    return candidates[0]


SEED_DIR = resolve_seed_dir()


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    embedding_model: str = "gemini-embedding-2-preview"
    collection_name: str = "drawing_similarity"
    chroma_dir: Path = CHROMA_DIR
    uploads_dir: Path = UPLOADS_DIR
    seed_dir: Path = SEED_DIR


def load_settings() -> Settings:
    load_dotenv(ROOT_DIR / ".env")
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    return Settings(gemini_api_key=api_key)


def ensure_directories(settings: Settings) -> None:
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
