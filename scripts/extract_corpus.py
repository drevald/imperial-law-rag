"""Пакетное извлечение текста из всех томов ПСЗ."""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import fitz

OLD_LETTERS = "ѣіѳѵѫѧѯѱ"


def slug_for(pdf: Path) -> str:
    years = pdf.stem.replace("Ros.Zakony.", "")
    return "zakony_" + re.sub(r"[^0-9A-Za-z]+", "_", years).strip("_")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dir", default="docs")
    parser.add_argument("--pattern", default="Ros.Zakony.*.pdf")
    parser.add_argument("--out", default="data")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    rows = []
    pdfs = sorted(Path(args.dir).glob(args.pattern))
    if not pdfs:
        raise SystemExit("PDF не найдены")

    for position, pdf in enumerate(pdfs, start=1):
        slug = slug_for(pdf)
        out_dir = Path(args.out) / slug

        if out_dir.exists() and any(out_dir.glob("page-*.txt")) and not args.force:
            print(f"[{position}/{len(pdfs)}] skip {slug}")
            continue

        out_dir.mkdir(parents=True, exist_ok=True)
        document = fitz.open(pdf)
        chars = 0
        old_letters = 0
        empty: list[int] = []

        for number, page in enumerate(document, start=1):
            text = page.get_text("text")
            (out_dir / f"page-{number:04d}.txt").write_text(text, encoding="utf-8")
            chars += len(text)
            old_letters += sum(ch.lower() in OLD_LETTERS for ch in text)
            if not text.strip():
                empty.append(number)

        row = {
            "volume": slug,
            "source": pdf.name,
            "pages": len(document),
            "chars": chars,
            "old_letters": old_letters,
            "empty_pages": empty,
        }
        rows.append(row)
        print(
            f"[{position}/{len(pdfs)}] {slug}: {len(document)} стр., "
            f"{chars} знаков, старых {old_letters}, пустых {len(empty)}"
        )

    summary = {
        "volumes": len(rows),
        "pages": sum(row["pages"] for row in rows),
        "chars": sum(row["chars"] for row in rows),
        "old_letters": sum(row["old_letters"] for row in rows),
        "rows": rows,
    }
    Path(args.out, "corpus_inventory.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(
        f"\nИтого: {summary['volumes']} томов, {summary['pages']} страниц, "
        f"{summary['chars']} знаков"
    )


if __name__ == "__main__":
    main()
