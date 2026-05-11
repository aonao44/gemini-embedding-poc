from __future__ import annotations

import mimetypes
import os
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = ROOT / "サンプルデータ_図面"
SUPPORTED_MIME_TYPES = {"image/png", "image/jpeg", "application/pdf"}


def detect_mime_type(path: Path) -> str:
    mime_type, _ = mimetypes.guess_type(str(path))
    if mime_type is None and path.suffix.lower() == ".pdf":
        return "application/pdf"
    return mime_type or "application/octet-stream"


def main() -> None:
    load_dotenv(ROOT / ".env")
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY が未設定です")

    client = genai.Client(api_key=api_key)
    files = sorted(path for path in SAMPLE_DIR.glob("*") if path.is_file())

    print(f"sample_dir={SAMPLE_DIR}")
    print(f"file_count={len(files)}")

    success_count = 0
    failures: list[tuple[str, str, str]] = []

    for index, path in enumerate(files, start=1):
        mime_type = detect_mime_type(path)
        size_mb = path.stat().st_size / (1024 * 1024)
        print(f"[{index:03d}/{len(files):03d}] testing {path.name} | mime={mime_type} | size={size_mb:.2f}MB")

        if mime_type not in SUPPORTED_MIME_TYPES:
            failures.append((path.name, mime_type, "unsupported mime type"))
            print("  -> FAIL unsupported mime type")
            continue

        try:
            payload = path.read_bytes()
            response = client.models.embed_content(
                model="gemini-embedding-2-preview",
                contents=[
                    types.Part.from_bytes(data=payload, mime_type=mime_type),
                ],
            )
            vector_length = len(response.embeddings[0].values)
            print(f"  -> OK vector_length={vector_length}")
            success_count += 1
        except Exception as exc:
            failures.append((path.name, mime_type, repr(exc)))
            print(f"  -> FAIL {exc!r}")

    print("\n=== Summary ===")
    print(f"success={success_count}")
    print(f"failure={len(failures)}")
    if failures:
        print("\n=== Failures ===")
        for filename, mime_type, error in failures:
            print(f"{filename} | {mime_type} | {error}")


if __name__ == "__main__":
    main()
