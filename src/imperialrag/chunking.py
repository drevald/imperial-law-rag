"""Чанкинг страниц: по абзацам, с сохранением номера статьи, если он есть."""

from __future__ import annotations

import re

from .models import Chunk, Page

_ARTICLE = re.compile(r"^\s*(?:Ст\.|Статья)\s*([0-9]+[а-яА-Я]?)\b", re.IGNORECASE)
_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def _split_long(line: str, max_chars: int) -> list[str]:
    if len(line) <= max_chars:
        return [line]
    parts: list[str] = []
    for sentence in _SENTENCE.split(line):
        if len(sentence) <= max_chars:
            parts.append(sentence)
        else:
            parts.extend(sentence[i:i + max_chars] for i in range(0, len(sentence), max_chars))
    return parts


def chunk_page(page: Page, max_chars: int = 1000, overlap: int = 150) -> list[Chunk]:
    chunks: list[Chunk] = []
    article: str | None = None
    current = ""
    index = 0

    def flush() -> None:
        nonlocal current, index
        text = current.strip()
        if not text:
            current = ""
            return
        chunks.append(
            Chunk(
                chunk_id=f"{page.volume}:{page.page:04d}:{index:03d}",
                volume=page.volume,
                page=page.page,
                article=article,
                text=text,
            )
        )
        index += 1
        current = ""

    for raw_line in page.text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        marker = _ARTICLE.match(line)
        if marker:
            flush()
            article = marker.group(1)
            current = line
            continue

        for part in _split_long(line, max_chars):
            if current and len(current) + len(part) + 1 > max_chars:
                flush()
                tail = current[-overlap:].lstrip() if overlap else ""
                candidate = f"{tail} {part}".strip()
                current = candidate if len(candidate) <= max_chars else part
            else:
                current = f"{current} {part}".strip()

    flush()
    return chunks
