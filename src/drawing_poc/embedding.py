from __future__ import annotations

from pathlib import Path

from google import genai
from google.genai import types


class GeminiEmbeddingService:
    def __init__(
        self,
        api_key: str,
        embedding_model: str,
    ) -> None:
        if not api_key:
            raise ValueError("GEMINI_API_KEY が未設定です。.env を確認してください。")

        self.client = genai.Client(api_key=api_key)
        self.embedding_model = embedding_model

    def embed_file(self, path: Path, mime_type: str) -> tuple[list[float], str]:
        payload = path.read_bytes()
        return self._embed_multimodal_bytes(payload, mime_type), "direct"

    def _embed_multimodal_bytes(self, payload: bytes, mime_type: str) -> list[float]:
        response = self.client.models.embed_content(
            model=self.embedding_model,
            contents=[
                types.Part.from_bytes(data=payload, mime_type=mime_type),
            ],
        )
        return self._extract_embedding_values(response)

    @staticmethod
    def _extract_embedding_values(response: object) -> list[float]:
        single_embedding = getattr(response, "embedding", None)
        if single_embedding is not None:
            return list(single_embedding.values)

        embeddings = getattr(response, "embeddings", None)
        if embeddings:
            return list(embeddings[0].values)

        raise ValueError("埋め込みレスポンスからベクトルを取得できませんでした。")
