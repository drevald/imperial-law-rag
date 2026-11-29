"""До/после RAG: один и тот же вопрос к голой модели и к пайплайну с томом."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from imperialrag.factory import build_pipeline  # noqa: E402

SYSTEM_BARE = """Ты — историк. Отвечай по своим знаниям, без доступа к документам.
Если не знаешь точного ответа — скажи "не знаю". Кратко, 2–3 предложения."""

DEFAULT_QUESTIONS = [
    "Что сказано в похвальной грамоте князю Василию Голицыну за крымский поход 1689 года?",
    "Кто такие Алешка Стрижев и Андрюшка Кондратьев?",
    "Что сделали с крымскими людьми за Белозеркой?",
]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--question", action="append", default=None)
    args = parser.parse_args()
    questions = args.question or DEFAULT_QUESTIONS

    pipeline, chunks = build_pipeline(offline=False)
    print(f"Чанков в индексе: {len(chunks)}")

    for question in questions:
        print("\n" + "=" * 70)
        print(f"Вопрос: {question}")

        print("\n--- Без RAG: только знания модели ---")
        try:
            bare = pipeline.llm.generate(
                SYSTEM_BARE, question, max_tokens=300, temperature=0.0
            )
        except Exception as exc:  # noqa: BLE001
            print(f"LLM недоступна: {exc}")
            return 1
        print(bare)

        print("\n--- С RAG: ответ по тому 1689–1699 ---")
        answer = pipeline.answer(question)
        print(answer.text)

        if answer.sources:
            print("\nИсточники:")
            for number, hit in enumerate(answer.sources, start=1):
                print(f"  [{number}] {hit.chunk.volume}, стр. {hit.chunk.page}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
