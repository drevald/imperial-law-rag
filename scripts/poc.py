"""Проверка концепта: поиск → ответ → цитата → отказ. Без Qdrant и bge-m3."""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from imperialrag.factory import build_pipeline  # noqa: E402

QUESTIONS: list[tuple[str, bool]] = [
    ("Что сделали с крымскими людьми за Белозеркой?", True),
    ("Как зовут гетмана, который упоминается в тексте?", True),
    ("Какая погода в Париже?", False),
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--offline", action="store_true", help="без LLM, экстрактивный режим")
    parser.add_argument("--top-k", type=int, default=5)
    args = parser.parse_args()

    try:
        pipeline, chunks = build_pipeline(offline=args.offline)
    except Exception as exc:  # noqa: BLE001
        print(f"Не удалось собрать индекс: {exc}")
        return 1

    mode = "extractive" if args.offline else os.environ.get(
        "LLM_MODEL", "qwen2.5:3b-instruct-q4_K_M"
    )
    print("RAG по странице 1689 года")
    print(f"Режим: {mode}")
    print(f"Чанков: {len(chunks)}\n")

    passed = 0
    for question, answerable in QUESTIONS:
        started = time.perf_counter()
        try:
            answer = pipeline.answer(question, top_k=args.top_k)
        except Exception as exc:  # noqa: BLE001
            print(f"LLM недоступна: {exc}")
            print("Проверь, что Ollama запущена и LLM_BASE_URL верный.")
            print("Или запусти: python scripts/poc.py --offline")
            return 1
        elapsed = time.perf_counter() - started

        has_citation = bool(answer.citations)
        ok = (not answer.refused) == answerable and (has_citation or not answerable)
        passed += int(ok)

        print(f"Вопрос: {question}")
        print(f"Ответ:  {answer.text}")
        if answer.sources:
            source = answer.sources[0].chunk
            print(f"Источник: {source.volume}, стр. {source.page}")
        print(f"Время:  {elapsed:.2f} с")
        print(f"Итог:   {'OK' if ok else 'FAIL'}\n")

    print(f"Пройдено: {passed}/{len(QUESTIONS)}")
    return 0 if passed == len(QUESTIONS) else 1


if __name__ == "__main__":
    raise SystemExit(main())
