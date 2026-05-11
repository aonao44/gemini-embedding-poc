from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import os
import shutil

from drawing_poc.embedding import GeminiEmbeddingService
from drawing_poc.files import StoredFile, persist_file, persist_uploaded_bytes
from drawing_poc.metadata import parse_metadata
from drawing_poc.vector_store import DrawingVectorStore


@dataclass(frozen=True)
class RegistrationResult:
    file_id: str
    filename: str
    skipped: bool
    method: str
    error: str = ""


class DrawingSearchService:
    def __init__(
        self,
        embedding_service: GeminiEmbeddingService,
        vector_store: DrawingVectorStore,
        uploads_dir: Path,
    ) -> None:
        self.embedding_service = embedding_service
        self.vector_store = vector_store
        self.uploads_dir = uploads_dir

    def register_source_file(self, source_path: Path, subdir: str = "") -> RegistrationResult:
        stored = persist_file(source_path, self.uploads_dir, subdir=subdir)
        return self._register_stored_file(stored)

    def register_uploaded_file(self, filename: str, payload: bytes) -> RegistrationResult:
        stored = persist_uploaded_bytes(filename, payload, self.uploads_dir)
        return self._register_stored_file(stored)

    def register_seed_directory(self, seed_dir: Path) -> list[RegistrationResult]:
        results: list[RegistrationResult] = []
        for path in sorted(seed_dir.glob("*")):
            if path.is_file():
                try:
                    results.append(self.register_source_file(path, subdir="seed"))
                except Exception as exc:
                    results.append(
                        RegistrationResult(
                            file_id=path.name,
                            filename=path.name,
                            skipped=True,
                            method="error",
                            error=str(exc),
                        )
                    )
        return results

    def rebuild_from_directory(self, source_dir: Path, subdir: str = "seed") -> list[RegistrationResult]:
        self.reset_all_data()
        results: list[RegistrationResult] = []
        for path in sorted(source_dir.glob("*")):
            if path.is_file():
                try:
                    results.append(self.register_source_file(path, subdir=subdir))
                except Exception as exc:
                    results.append(
                        RegistrationResult(
                            file_id=path.name,
                            filename=path.name,
                            skipped=True,
                            method="error",
                            error=str(exc),
                        )
                    )
        return results

    def search_by_source_file(self, source_path: Path, limit: int) -> tuple[StoredFile, list[dict[str, str | float]]]:
        stored = persist_file(source_path, self.uploads_dir, subdir="queries")
        return stored, self.search_by_stored_file(stored, limit)

    def search_by_uploaded_file(self, filename: str, payload: bytes, limit: int) -> tuple[StoredFile, list[dict[str, str | float]]]:
        stored = persist_uploaded_bytes(filename, payload, self.uploads_dir)
        return stored, self.search_by_stored_file(stored, limit)

    def search_by_registered_id(self, file_id: str, limit: int) -> tuple[dict[str, str], list[dict[str, str | float]]]:
        items = {item["id"]: item for item in self.vector_store.list_items()}
        if file_id not in items:
            raise ValueError("選択された登録済み図面が見つかりません。")
        reference = items[file_id]
        embedding, _ = self.embedding_service.embed_file(
            Path(reference["stored_path"]),
            reference["mime_type"],
        )
        matches = self.vector_store.query(embedding, limit + 1)
        matches = [match for match in matches if match["id"] != file_id][:limit]
        return reference, matches

    def list_registered_items(self) -> list[dict[str, str]]:
        return self.vector_store.list_items()

    def reset_all_data(self) -> None:
        self.vector_store.reset()
        if self.uploads_dir.exists():
            shutil.rmtree(self.uploads_dir)
        self.uploads_dir.mkdir(parents=True, exist_ok=True)

    def _register_stored_file(self, stored: StoredFile) -> RegistrationResult:
        file_id = stored.original_name
        if self.vector_store.exists(file_id):
            self._cleanup_ephemeral_file(stored)
            return RegistrationResult(
                file_id=file_id,
                filename=stored.original_name,
                skipped=True,
                method="skipped",
                error="",
            )

        embedding, method = self.embedding_service.embed_file(stored.saved_path, stored.mime_type)
        metadata = parse_metadata(stored.original_name)
        metadata.update(
            {
                "mime_type": stored.mime_type,
                "stored_path": str(stored.saved_path),
                "preview_path": str(stored.preview_path or stored.saved_path),
            }
        )
        self.vector_store.upsert(file_id, embedding, metadata)
        return RegistrationResult(
            file_id=file_id,
            filename=stored.original_name,
            skipped=False,
            method=method,
            error="",
        )

    def search_by_stored_file(self, stored: StoredFile, limit: int) -> list[dict[str, str | float]]:
        embedding, _ = self.embedding_service.embed_file(stored.saved_path, stored.mime_type)
        return self.vector_store.query(embedding, limit)

    @staticmethod
    def _cleanup_ephemeral_file(stored: StoredFile) -> None:
        filename = stored.saved_path.name
        if "_" not in filename:
            return
        prefix = filename.split("_", 1)[0]
        if len(prefix) != 32:
            return
        try:
            int(prefix, 16)
        except ValueError:
            return

        for path in [stored.saved_path, stored.preview_path]:
            if path and path.exists():
                os.remove(path)
