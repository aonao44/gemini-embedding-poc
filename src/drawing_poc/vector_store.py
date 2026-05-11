from __future__ import annotations

from pathlib import Path

import chromadb


class DrawingVectorStore:
    def __init__(self, persist_dir: Path, collection_name: str) -> None:
        self.client = chromadb.PersistentClient(path=str(persist_dir))
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def exists(self, file_id: str) -> bool:
        result = self.collection.get(ids=[file_id])
        return bool(result["ids"])

    def upsert(
        self,
        file_id: str,
        embedding: list[float],
        metadata: dict[str, str],
    ) -> None:
        self.collection.upsert(
            ids=[file_id],
            embeddings=[embedding],
            metadatas=[metadata],
            documents=[metadata.get("filename", file_id)],
        )

    def list_items(self) -> list[dict[str, str]]:
        result = self.collection.get(include=["metadatas"])
        items: list[dict[str, str]] = []
        for item_id, metadata in zip(result["ids"], result["metadatas"]):
            merged = {"id": item_id}
            if metadata:
                merged.update({key: str(value) for key, value in metadata.items()})
            items.append(merged)
        return sorted(items, key=lambda item: item.get("filename", ""))

    def query(self, embedding: list[float], limit: int) -> list[dict[str, str | float]]:
        result = self.collection.query(
            query_embeddings=[embedding],
            n_results=limit,
            include=["metadatas", "distances", "documents"],
        )

        matches: list[dict[str, str | float]] = []
        for item_id, metadata, distance in zip(
            result["ids"][0],
            result["metadatas"][0],
            result["distances"][0],
        ):
            similarity = max(0.0, 1.0 - float(distance))
            row: dict[str, str | float] = {
                "id": item_id,
                "similarity": similarity,
            }
            if metadata:
                row.update({key: str(value) for key, value in metadata.items()})
            matches.append(row)
        return matches

    def reset(self) -> None:
        self.client.delete_collection(name=self.collection.name)
        self.collection = self.client.get_or_create_collection(
            name=self.collection.name,
            metadata={"hnsw:space": "cosine"},
        )
