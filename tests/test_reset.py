from __future__ import annotations

from pathlib import Path

from drawing_poc.service import DrawingSearchService


class ResettableVectorStore:
    def __init__(self) -> None:
        self.reset_called = False

    def reset(self) -> None:
        self.reset_called = True

    def exists(self, file_id: str) -> bool:
        return False

    def upsert(self, file_id: str, embedding: list[float], metadata: dict[str, str]) -> None:
        return None

    def list_items(self) -> list[dict[str, str]]:
        return []

    def query(self, embedding: list[float], limit: int) -> list[dict[str, str | float]]:
        return []


class DummyEmbeddingService:
    def embed_file(self, path: Path, mime_type: str) -> tuple[list[float], str]:
        return [0.1], "direct"


def test_reset_all_data_clears_uploads_dir(tmp_path: Path) -> None:
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    (uploads_dir / "sample.txt").write_text("x")

    store = ResettableVectorStore()
    service = DrawingSearchService(DummyEmbeddingService(), store, uploads_dir)

    service.reset_all_data()

    assert store.reset_called is True
    assert uploads_dir.exists()
    assert list(uploads_dir.iterdir()) == []
