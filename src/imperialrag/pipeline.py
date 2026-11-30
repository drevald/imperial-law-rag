"""Ответ по найденным фрагментам с цитатами: том, страница, статья."""

from __future__ import annotations

import re

from .llm import INSUFFICIENT, LLM
from .models import Answer, RetrievedChunk
from .retrieval import HybridRetriever

SYSTEM_PROMPT = """Ты — историк права, отвечающий по документам Российской империи.
Отвечай ТОЛЬКО по фрагментам внутри <context>. Ничего не выдумывай.

Правила:
1. Каждый факт подкрепляй ссылкой [n] на фрагмент.
2. Указывай том и страницу, если они есть в подписи фрагмента.
3. Не осовременивай смысл молча: если пересказываешь старую норму, помечай это.
4. Если ответа в фрагментах нет — ответь ровно: НЕДОСТАТОЧНО_ДАННЫХ.
5. Имена, титулы и названия не переводи и не заменяй.
6. Устаревшие слова: «языкъ/языки» — пленник/пленники, «животъ» — жизнь,
   «бить челомъ» — подавать прошение.
7. Формат: «... побили и взяли пленных [1].» Ссылка обязательна в каждом
   предложении, где есть факт.
8. В ПСЗ запись вида «1340. — Іюня 19.» — это номер закона и дата, а не год.
   Год смотри в колонтитуле (например, 1689). Не называй номер закона годом.
"""

_CITATION = re.compile(r"\[(\d+)\]")
_LAW_HEADER = re.compile(
    r"(\d{1,4})\.\s*[—–-]\s*([А-Яа-яЁё]+)\s+(\d{1,2})\b"
)

_REPAIR = (
    "\n\nВ предыдущем ответе не было ссылок [n]. Повтори ответ и обязательно "
    "добавь ссылку на фрагмент после каждого факта."
)


class RAGPipeline:
    def __init__(self, retriever: HybridRetriever, llm: LLM, top_k: int = 5) -> None:
        self.retriever = retriever
        self.llm = llm
        self.top_k = top_k

    def _generate(
        self,
        user_prompt: str,
        sources_count: int,
    ) -> tuple[str, bool, list[int]]:
        text = self.llm.generate(
            SYSTEM_PROMPT, user_prompt, max_tokens=500, temperature=0.0
        ).strip()
        refused = INSUFFICIENT in text
        citations: list[int] = []
        if not refused:
            citations = sorted(
                {
                    int(match)
                    for match in _CITATION.findall(text)
                    if 1 <= int(match) <= sources_count
                }
            )
        return text, refused, citations

    def answer(
        self,
        question: str,
        top_k: int | None = None,
        volume: str | None = None,
    ) -> Answer:
        retrieved = self.retriever.search(question, top_k or self.top_k, volume=volume)
        if not retrieved:
            return Answer(text=INSUFFICIENT, refused=True)

        context = _build_context(retrieved)
        user_prompt = (
            f"<context>\n{context}\n</context>\n\n"
            f"Вопрос: {question}"
        )
        text, refused, citations = self._generate(user_prompt, len(retrieved))

        # Модель иногда игнорирует формат. Один повтор, потом оставляем как есть.
        if not refused and not citations:
            retry_text, retry_refused, retry_citations = self._generate(
                user_prompt + _REPAIR, len(retrieved)
            )
            if not retry_refused:
                text, refused, citations = retry_text, retry_refused, retry_citations

        return Answer(
            text=text,
            refused=refused,
            citations=citations,
            sources=retrieved,
        )


def _build_context(chunks: list[RetrievedChunk]) -> str:
    parts: list[str] = []
    for number, retrieved in enumerate(chunks, start=1):
        chunk = retrieved.chunk
        article = f" ст. {chunk.article}" if chunk.article else ""
        law = _LAW_HEADER.search(chunk.text)
        law_info = f" law={law.group(1)} date={law.group(2)} {law.group(3)}" if law else ""
        parts.append(
            f"[{number}] doc={chunk.volume} p={chunk.page}{article}{law_info}\n{chunk.text}"
        )
    return "\n\n".join(parts)
