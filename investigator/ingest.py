"""File ingestion: turn files on disk into Document objects.

Supported formats: .txt / .md / .log (plain text), .csv, .json, .pdf.
Directories are walked recursively. Unsupported or unreadable files are
skipped and reported.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import List, Tuple

from .models import Document

TEXT_EXTS = {".txt", ".md", ".log", ".text"}
SUPPORTED_EXTS = TEXT_EXTS | {".csv", ".json", ".pdf"}


def _read_text(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _read_csv(path: Path) -> str:
    rows: List[str] = []
    with path.open("r", encoding="utf-8", errors="replace", newline="") as fh:
        reader = csv.reader(fh)
        for row in reader:
            rows.append(" | ".join(row))
    return "\n".join(rows)


def _read_json(path: Path) -> str:
    data = json.loads(path.read_text(encoding="utf-8", errors="replace"))
    # Flatten to a readable, searchable text blob.
    return json.dumps(data, ensure_ascii=False, indent=2)


def _read_pdf(path: Path) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:  # pragma: no cover
        raise RuntimeError(
            "PDF support requires 'pypdf'. Install with: pip install pypdf"
        ) from exc
    reader = PdfReader(str(path))
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n".join(parts)


def ingest_file(path: Path) -> Document:
    """Ingest a single supported file into a Document. Raises on failure."""
    ext = path.suffix.lower()
    if ext in TEXT_EXTS:
        text, kind = _read_text(path), "text"
    elif ext == ".csv":
        text, kind = _read_csv(path), "csv"
    elif ext == ".json":
        text, kind = _read_json(path), "json"
    elif ext == ".pdf":
        text, kind = _read_pdf(path), "pdf"
    else:
        raise ValueError(f"Unsupported file type: {ext}")

    return Document.create(
        source=str(path),
        title=path.name,
        text=text,
        kind=kind,
        metadata={"bytes": path.stat().st_size},
    )


def ingest_path(path_str: str) -> Tuple[List[Document], List[str]]:
    """Ingest a file or directory.

    Returns (documents, skipped_paths).
    """
    root = Path(path_str).expanduser()
    docs: List[Document] = []
    skipped: List[str] = []

    if not root.exists():
        return docs, [str(root)]

    candidates = [root] if root.is_file() else sorted(
        p for p in root.rglob("*") if p.is_file()
    )

    for p in candidates:
        if p.suffix.lower() not in SUPPORTED_EXTS:
            skipped.append(str(p))
            continue
        try:
            docs.append(ingest_file(p))
        except Exception:
            skipped.append(str(p))

    return docs, skipped
