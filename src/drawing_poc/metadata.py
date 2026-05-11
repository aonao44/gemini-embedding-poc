from __future__ import annotations

from pathlib import Path
import re
import unicodedata


THICKNESS_PATTERN = re.compile(r"(?P<thickness>\d+(?:\.\d+)?)\s*mm", re.IGNORECASE)


def normalize_text(value: str) -> str:
    return unicodedata.normalize("NFKC", value).strip()


def parse_metadata(filename: str) -> dict[str, str]:
    stem = normalize_text(Path(filename).stem)
    stem = re.sub(r"^\d+[_-]", "", stem)
    parts = [part for part in stem.split("_") if part]

    product_name = normalize_text(parts[0]) if parts else stem
    thickness = ""

    for part in reversed(parts):
        match = THICKNESS_PATTERN.search(normalize_text(part))
        if match:
            thickness = f"{match.group('thickness')}mm"
            break

    return {
        "filename": filename,
        "product_name": product_name,
        "thickness": thickness,
    }

