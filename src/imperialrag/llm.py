"""LLM-клиенты: OpenAI-совместимый (Ollama / vLLM) и офлайн-экстрактор для тестов."""

from __future__ import annotations

import re
from typing import Protocol

import httpx

from .sparse import tokenize

INSUFFICIENT = "НЕДОСТАТОЧНО_ДАННЫХ"


class LLM(Protocol):
    def generate(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> str: ...


class OpenAICompatLLM:
    def __init__(
        self,
        base_url: str,
        model: str,
        api_key: str = "",
        timeout: float = 120.0,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.timeout = timeout

    def generate(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> str:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        with httpx.Client(timeout=self.timeout) as client:
            response = client.post(
                f"{self.base_url}/chat/completions", json=payload, headers=headers
            )
            response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()


_BLOCK = re.compile(r"\[(\d+)\]\s+doc=[^\n]*\n(.*?)(?=\n\n\[\d+\]|\n</context>|\Z)", re.S)
_QUESTION = re.compile(r"Вопрос:\s*(.+)")


class ExtractiveLLM:
    """Офлайн-заглушка: выбирает лучшее предложение из контекста.

    Нужна, чтобы eval и тесты проверяли retrieval, RBAC и защиту от injection
    без GPU. Качество ответа при этом, конечно, не как у Qwen.
    """

    def generate(
        self,
        system: str,
        user: str,
        *,
        max_tokens: int = 512,
        temperature: float = 0.0,
    ) -> str:
        from .normalize import normalize_for_index

        match = _QUESTION.search(user)
        question_tokens = (
            set(tokenize(normalize_for_index(match.group(1)))) if match else set()
        )

        best_density = 0.0
        best_matches = 0
        best_number = ""
        best_sentence = ""

        for number, text in _BLOCK.findall(user):
            flat = " ".join(text.split())
            for sentence in re.split(r"(?<=[.!?;])\s+", flat):
                matches = len(question_tokens & set(tokenize(normalize_for_index(sentence))))
                if matches == 0 or len(sentence) <= 20:
                    continue
                # Длинные абзацы не должны выигрывать только за счёт объёма.
                density = matches / (1 + len(sentence) / 400)
                if density > best_density:
                    best_density = density
                    best_matches = matches
                    best_number = number
                    best_sentence = sentence.strip()

        coverage = best_matches / max(1, len(question_tokens))
        if best_matches == 0 or coverage < 0.2:
            return INSUFFICIENT
        return f"{best_sentence} [{best_number}]"
