"""Демо на одной странице 1689 года."""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from imperialrag.factory import build_pipeline  # noqa: E402

QUESTIONS = [
    "Что сделали с крымскими людьми за Белозеркой?",
    "Как зовут гетмана, который упоминается в тексте?",
    "Какая погода в Париже?",
]


def main() -> None:
    pipeline, chunks = build_pipeline(offline=True)
    print(f"Чанков: {len(chunks)}\n")

    for question in QUESTIONS:
        answer = pipeline.answer(question)
        print(f"Вопрос: {question}")
        print(f"Ответ: {answer.text}")
        if answer.sources:
            top = answer.sources[0].chunk
            print(f"Источник: {top.volume}, стр. {top.page}")
        print()


if __name__ == "__main__":
    main()
