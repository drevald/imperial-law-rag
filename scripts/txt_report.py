"""Проверка TXT-экспорта FineReader перед индексацией."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from imperialrag.io import read_text, split_pages  # noqa: E402

OLD_LETTERS = "ѣіѳѵѫѧѯѱ"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--path", required=True, help="файл или папка с TXT")
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args()

    target = Path(args.path)
    files = [target] if target.is_file() else sorted(target.glob("*.txt"))
    if not files:
        raise SystemExit(f"В {target} нет .txt")

    rows = []
    for file in files:
        text = read_text(file)
        pages = split_pages(text)
        rows.append(
            {
                "file": file.name,
                "pages": len(pages),
                "chars": len(text),
                "old_letters": sum(ch.lower() in OLD_LETTERS for ch in text),
                "page_breaks": text.count("\f"),
                "non_ascii": not text.isascii(),
            }
        )

    print(f"{'файл':<32}{'стр':>5}{'знаков':>9}{'старых':>8}{'разрывы':>8}")
    for row in rows:
        print(
            f"{row['file']:<32}{row['pages']:>5}{row['chars']:>9}"
            f"{row['old_letters']:>8}{row['page_breaks']:>5}"
        )

    summary = {
        "files": len(rows),
        "pages": sum(row["pages"] for row in rows),
        "old_letters": sum(row["old_letters"] for row in rows),
        "files_without_page_breaks": sum(
            1 for row in rows if row["pages"] == 1 and row["chars"] > 5000
        ),
    }
    print("\n" + json.dumps(summary, ensure_ascii=False, indent=2))

    if summary["files_without_page_breaks"]:
        print(
            "\n[!] Есть большие файлы без разрывов страниц. Цитаты будут врать:"
            " экспортируй по странице или включи form feed."
        )


if __name__ == "__main__":
    main()
