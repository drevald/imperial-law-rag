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
"""

_CITATION = re.compile(r"\[(\d+)\]")


class RAGPipeline:
    def __init__(self, retriever: HybridRetriever, llm: LLM, top_k: int = 5) -> None:
        self.retriever = retriever
        self.llm = llm
        self.top_k = top_k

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
        text = self.llm.generate(
            SYSTEM_PROMPT, user_prompt, max_tokens=500, temperature=0.0
        ).strip()

        refused = INSUFFICIENT in text
        citations = []
        if not refused:
            citations = sorted(
                {
                    int(match)
                    for match in _CITATION.findall(text)
                    if 1 <= int(match) <= len(retrieved)
                }
            )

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
        parts.append(
            f"[{number}] doc={chunk.volume} p={chunk.page}{article}\n{chunk.text}"
        )
    return "\n\n".join(parts)
