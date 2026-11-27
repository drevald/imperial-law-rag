"""Извлечение текста по страницам из searchable PDF (экспорт ABBYY FineReader)."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

OLD_LETTERS = "ѣіѳѵѫѧѯѱ"


def analyze_page(text: str) -> dict:
    suspicious = re.findall(r"\d+&|[A-Za-z]{2,}|\^", text)
    return {
        "chars": len(text),
        "words": len(text.split()),
        "old_letters": sum(ch.lower() in OLD_LETTERS for ch in text),
        "hyphen_breaks": len(re.findall(r"[А-Яа-яё]-[ \t]*\n", text)),
        "suspicious": suspicious[:10],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--pdf", required=True)
    parser.add_argument("--out", default=".\pages-text")
    parser.add_argument("--min-chars", type=int, default=50)
    args = parser.parse_args()

    try:
        import fitz  # pymupdf
    except ImportError as exc:
        raise SystemExit("Установи PyMuPDF: pip install pymupdf") from exc

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    document = fitz.open(args.pdf)
    meta: list[dict] = []
    total_old = 0
    empty_pages: list[int] = []
    thin_pages: list[int] = []

    for number, page in enumerate(document, start=1):
        text = page.get_text("text")
        stats = analyze_page(text)
        total_old += stats["old_letters"]

        (out_dir / f"page-{number:04d}.txt").write_text(text, encoding="utf-8")

        if not text.strip():
            empty_pages.append(number)
        elif stats["chars"] < args.min_chars:
            thin_pages.append(number)

        meta.append({"page": number, **stats})

    (out_dir / "meta.jsonl").write_text(
        "\n".join(json.dumps(item, ensure_ascii=False) for item in meta),
        encoding="utf-8",
    )

    print(f"Страниц: {len(meta)}")
    print(f"Дореформенных букв: {total_old}")
    if empty_pages:
        print(f"Без текстового слоя: {empty_pages[:20]}{' ...' if len(empty_pages) > 20 else ''}")
    if thin_pages:
        print(f"Подозрительно мало текста: {thin_pages[:20]}{' ...' if len(thin_pages) > 20 else ''}")
    print(f"Текст по страницам: {out_dir}")
    print(f"Метаданные: {out_dir / 'meta.jsonl'}")


if __name__ == "__main__":
    main()
