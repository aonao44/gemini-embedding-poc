from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import mimetypes
import shutil
import uuid

import fitz
from PIL import Image


SUPPORTED_IMAGE_MIME_TYPES = {"image/png", "image/jpeg"}
SUPPORTED_MIME_TYPES = SUPPORTED_IMAGE_MIME_TYPES | {"application/pdf"}


@dataclass(frozen=True)
class StoredFile:
    original_name: str
    saved_path: Path
    mime_type: str
    preview_path: Path | None


def detect_mime_type(path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(str(path))
    if mime_type is None and path.suffix.lower() == ".pdf":
        return "application/pdf"
    return mime_type or "application/octet-stream"


def ensure_supported_mime_type(mime_type: str) -> None:
    if mime_type not in SUPPORTED_MIME_TYPES:
        raise ValueError("対応形式は PNG / JPEG / PDF のみです。")


def validate_file_content(path: Path, mime_type: str) -> None:
    if mime_type in SUPPORTED_IMAGE_MIME_TYPES:
        try:
            with Image.open(path) as image:
                image.verify()
        except Exception as exc:
            raise ValueError(f"画像ファイルが不正です: {path.name}") from exc
        return

    if mime_type == "application/pdf":
        header = path.read_bytes()[:5]
        if header != b"%PDF-":
            raise ValueError(f"PDF ファイルが不正です: {path.name}")


def persist_file(source_path: Path, uploads_dir: Path, subdir: str = "") -> StoredFile:
    mime_type = detect_mime_type(source_path)
    ensure_supported_mime_type(mime_type)
    validate_file_content(source_path, mime_type)

    target_dir = uploads_dir / subdir if subdir else uploads_dir
    target_dir.mkdir(parents=True, exist_ok=True)

    safe_name = source_path.name
    target_path = target_dir / safe_name
    if not target_path.exists():
        shutil.copy2(source_path, target_path)

    preview_path = build_preview(target_path, mime_type)
    return StoredFile(
        original_name=source_path.name,
        saved_path=target_path,
        mime_type=mime_type,
        preview_path=preview_path,
    )


def persist_uploaded_bytes(filename: str, payload: bytes, uploads_dir: Path) -> StoredFile:
    temp_name = f"{uuid.uuid4().hex}_{filename}"
    target_path = uploads_dir / temp_name
    target_path.parent.mkdir(parents=True, exist_ok=True)

    mime_type = detect_mime_type(target_path)
    ensure_supported_mime_type(mime_type)
    target_path.write_bytes(payload)
    validate_file_content(target_path, mime_type)

    preview_path = build_preview(target_path, mime_type)
    return StoredFile(
        original_name=filename,
        saved_path=target_path,
        mime_type=mime_type,
        preview_path=preview_path,
    )


def build_preview(path: Path, mime_type: str) -> Path | None:
    if mime_type in SUPPORTED_IMAGE_MIME_TYPES:
        return path
    if mime_type != "application/pdf":
        return None

    preview_dir = path.parent / ".previews"
    preview_dir.mkdir(parents=True, exist_ok=True)
    preview_path = preview_dir / f"{path.stem}.png"
    if preview_path.exists():
        return preview_path

    doc = fitz.open(path)
    try:
        page = doc.load_page(0)
        pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
        pix.save(preview_path)
    finally:
        doc.close()
    return preview_path
