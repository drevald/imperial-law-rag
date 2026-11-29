"""Быстрая инвентаризация PDF: страницы, текстовый слой, старые буквы."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import fitz

OLD_LETTERS = "ѣіѳѵѫѧѯѱ"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="docs")
    parser.add_argument("--pattern", default="*.pdf")
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args()

    rows = []
    for pdf in sorted(Path(args.dir).glob(args.pattern)):
        try:
            document = fitz.open(pdf)
        except Exception as exc:  # noqa: BLE001
            rows.append({"name": pdf.name, "error": str(exc)})
            continue

        pages = len(document)
        samples = []
        for index in {0, min(10, pages - 1), pages // 2}:
            text = document[index].get_text("text")
            samples.append(text)
        sample = max(samples, key=len)

        rows.append(
            {
                "name": pdf.name,
                "pages": pages,
                "sample_chars": len(sample),
                "old_letters": sum(ch.lower() in OLD_LETTERS for ch in sample),
                "replacement": sample.count("\ufffd"),
            }
        )

    print(f"{'файл':<42}{'стр':>6}{'знаков':>9}{'старых':>8}{'?':>5}")
    for row in rows:
        if "error" in row:
            print(f"{row['name']:<42} ERROR {row['error']}")
            continue
        print(
            f"{row['name']:<42}{row['pages']:>6}{row['sample_chars']:>9}"
            f"{row['old_letters']:>8}{row['replacement']:>5}"
        )

    summary = {
        "files": len(rows),
        "pages": sum(row.get("pages", 0) for row in rows),
        "with_text": sum(1 for row in rows if row.get("sample_chars", 0) > 100),
        "without_text": [row["name"] for row in rows if row.get("sample_chars", 0) <= 100],
    }
    print("\n" + json.dumps(summary, ensure_ascii=False, indent=2))

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8"
        )


if __name__ == "__main__":
    main()
