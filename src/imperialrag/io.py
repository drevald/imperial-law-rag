"""Чтение TXT из ABBYY FineReader: кодировки и границы страниц."""

from __future__ import annotations

from pathlib import Path

_ENCODINGS = ("utf-8-sig", "utf-8", "cp1251")


def read_text(path: Path) -> str:
    for encoding in _ENCODINGS:
        try:
            return path.read_text(encoding=encoding)
        except UnicodeDecodeError:
            continue
    return path.read_text(encoding="utf-8", errors="replace")


def split_pages(text: str) -> list[str]:
    """Страницы разделяются form feed (\\f) — так экспортирует FineReader."""
    parts = [part.strip() for part in text.split("\f") if part.strip()]
    return parts or ([text.strip()] if text.strip() else [])
