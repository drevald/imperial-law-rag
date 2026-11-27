"""Eval retrieval: попал ли нужный страничный фрагмент в top-k."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from imperialrag.factory import build_pipeline  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--golden", default=str(ROOT / "evals" / "golden.jsonl"))
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--json-out", default=None)
    args = parser.parse_args()

    pipeline, chunks = build_pipeline(offline=True)
    items = [
        json.loads(line)
        for line in Path(args.golden).read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]

    rows = []
    for item in items:
        answer = pipeline.answer(item["question"], top_k=args.top_k)
        pages = [hit.chunk.page for hit in answer.sources]
        expected = set(item["expected_pages"])
        rank = next((index + 1 for index, page in enumerate(pages) if page in expected), None)
        rows.append(
            {
                "id": item["id"],
                "hit": rank is not None,
                "rank": rank,
                "mrr": round(1.0 / rank, 3) if rank else 0.0,
                "citation_ok": bool(set(pages) & expected) and bool(answer.citations),
                "refused": answer.refused,
                "pages": pages,
            }
        )

    print(f"{'id':<6}{'hit':<6}{'rank':<6}{'mrr':<7}{'cite':<6}страницы")
    for row in rows:
        print(
            f"{row['id']:<6}{'ok' if row['hit'] else 'FAIL':<6}"
            f"{row['rank'] or '-':<6}{row['mrr']:<7}"
            f"{'ok' if row['citation_ok'] else '-':<6}{row['pages']}"
        )

    summary = {
        "questions": len(rows),
        "chunks": len(chunks),
        "hit_rate": round(sum(row["hit"] for row in rows) / max(1, len(rows)), 3),
        "mrr": round(sum(row["mrr"] for row in rows) / max(1, len(rows)), 3),
        "citation_rate": round(
            sum(row["citation_ok"] for row in rows) / max(1, len(rows)), 3
        ),
    }
    print("\n" + json.dumps(summary, ensure_ascii=False, indent=2))

    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"summary": summary, "rows": rows}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )


if __name__ == "__main__":
    main()
