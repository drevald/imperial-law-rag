"""CLI: вопрос к корпусу."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from imperialrag.factory import build_pipeline  # noqa: E402
from imperialrag.modernize import modernize_spelling  # noqa: E402


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("question")
    parser.add_argument("--offline", action="store_true", help="без LLM, экстрактивный режим")
    parser.add_argument("--volume", default=None)
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--modern", action="store_true", help="показать современную орфографию")
    args = parser.parse_args()

    pipeline, chunks = build_pipeline(offline=args.offline)
    answer = pipeline.answer(args.question, top_k=args.top_k, volume=args.volume)

    print(f"\nВопрос: {args.question}")
    print(f"Чанков в индексе: {len(chunks)}\n")
    print(answer.text)

    print("\nИсточники:")
    if answer.refused:
        print("  нет релевантных фрагментов")
    else:
        for number, hit in enumerate(answer.sources, start=1):
            chunk = hit.chunk
            article = f", ст. {chunk.article}" if chunk.article else ""
            print(f"  [{number}] {chunk.volume}, стр. {chunk.page}{article}")
            print(f"      {chunk.text[:220]}")
            if args.modern:
                print(f"      Совр.: {modernize_spelling(chunk.text)[:220]}")


if __name__ == "__main__":
    main()
