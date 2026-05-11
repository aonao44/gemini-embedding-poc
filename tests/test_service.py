from __future__ import annotations

from pathlib import Path

from PIL import Image

from drawing_poc.service import DrawingSearchService


class FakeEmbeddingService:
    def __init__(self) -> None:
        self.calls: list[tuple[Path, str]] = []

    def embed_file(self, path: Path, mime_type: str) -> tuple[list[float], str]:
        self.calls.append((path, mime_type))
        return [0.1, 0.2, 0.3], "direct"


class FakeVectorStore:
    def __init__(self) -> None:
        self.records: dict[str, dict[str, str]] = {}

    def exists(self, file_id: str) -> bool:
        return file_id in self.records

    def upsert(self, file_id: str, embedding: list[float], metadata: dict[str, str]) -> None:
        self.records[file_id] = metadata

    def list_items(self) -> list[dict[str, str]]:
        return [{"id": key, **value} for key, value in self.records.items()]

    def query(self, embedding: list[float], limit: int) -> list[dict[str, str | float]]:
        return []


def test_register_uploaded_duplicate_cleans_temp_file(tmp_path: Path) -> None:
    uploads_dir = tmp_path / "uploads"
    uploads_dir.mkdir()
    vector_store = FakeVectorStore()
    vector_store.records["sample.png"] = {
        "filename": "sample.png",
        "stored_path": str(tmp_path / "existing.png"),
        "preview_path": str(tmp_path / "existing.png"),
        "mime_type": "image/png",
    }
    service = DrawingSearchService(FakeEmbeddingService(), vector_store, uploads_dir)

    image_path = tmp_path / "sample.png"
    Image.new("RGB", (10, 10), color="white").save(image_path, format="PNG")

    result = service.register_uploaded_file("sample.png", image_path.read_bytes())

    assert result.skipped is True
    assert list(uploads_dir.iterdir()) == []


def test_search_by_registered_id_filters_self_match(tmp_path: Path) -> None:
    vector_store = FakeVectorStoreWithQuery()
    reference_path = tmp_path / "reference.png"
    reference_path.write_bytes(b"x")
    vector_store.records["reference.png"] = {
        "filename": "reference.png",
        "stored_path": str(reference_path),
        "preview_path": str(reference_path),
        "mime_type": "image/png",
        "product_name": "ref",
        "thickness": "1.0mm",
    }
    service = DrawingSearchService(FakeEmbeddingService(), vector_store, tmp_path)

    reference, matches = service.search_by_registered_id("reference.png", 5)

    assert reference["filename"] == "reference.png"
    assert [match["id"] for match in matches] == ["other.png"]


class FakeVectorStoreWithQuery(FakeVectorStore):
    def query(self, embedding: list[float], limit: int) -> list[dict[str, str | float]]:
        return [
            {"id": "reference.png", "filename": "reference.png", "similarity": 1.0},
            {"id": "other.png", "filename": "other.png", "similarity": 0.9},
        ]
