"""Приведение дореформенной орфографии к современной.

Правила меняют только графику и небольшой набор служебных слов. Лексику
(«животъ» → «жизнь») и грамматику они не трогают — для этого нужен LLM
со словарём и проверкой человеком.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .normalize import dehyphenate, normalize_old_orthography

# Порядок важен: длинные окончания раньше коротких.
_ENDINGS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"ския\b"), "ские"),
    (re.compile(r"кия\b"), "кие"),
    (re.compile(r"гия\b"), "гие"),
    (re.compile(r"хия\b"), "хие"),
    (re.compile(r"ыя\b"), "ые"),
    (re.compile(r"аго\b"), "ого"),
    (re.compile(r"яго\b"), "его"),
    (re.compile(r"омъ\b"), "ом"),
    (re.compile(r"емъ\b"), "ем"),
    (re.compile(r"ахъ\b"), "ах"),
    (re.compile(r"яхъ\b"), "ях"),
    (re.compile(r"овъ\b"), "ов"),
    (re.compile(r"евъ\b"), "ев"),
    (re.compile(r"ъ\b"), ""),
)

# Служебные слова, замена которых не ломает смысл.
_WORDS = {
    "дабы": "чтобы",
    "токмо": "только",
    "паки": "снова",
    "зело": "очень",
    "понеже": "поскольку",
    "аще": "если",
    "тако": "так",
    "яко": "как",
    "сие": "это",
    "сей": "этот",
    "оный": "тот",
    "оная": "та",
    "оное": "то",
    "оные": "те",
    "вкупе": "вместе",
    "дондеже": "пока",
    "ея": "её",
}

_WORD_RE = re.compile(
    r"\b(" + "|".join(sorted(_WORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)

# Слова, которые нельзя заменять вслепую: значение зависит от контекста.
GLOSSARY: dict[str, tuple[str, str]] = {
    "живот": ("жизнь", "может также значить имущество или скот"),
    "язык": ("пленник", "также народ или речь"),
    "челом": ("прошение", "бить челом — подавать прошение"),
    "понеже": ("поскольку", ""),
    "дабы": ("чтобы", ""),
    "учинить": ("совершить, установить", "зависит от статьи"),
}


@dataclass(frozen=True)
class TermHit:
    term: str
    meaning: str
    note: str


def _match_case(source: str, replacement: str) -> str:
    if source.isupper():
        return replacement.upper()
    if source[:1].isupper():
        return replacement.capitalize()
    return replacement


def modernize_spelling(text: str) -> str:
    """Орфография и служебные слова. Смысл и термины не меняются."""
    text = dehyphenate(text)
    text = normalize_old_orthography(text)

    for pattern, replacement in _ENDINGS:
        text = pattern.sub(replacement, text)

    return _WORD_RE.sub(
        lambda match: _match_case(match.group(0), _WORDS[match.group(0).lower()]),
        text,
    )


def find_archaic_terms(text: str) -> list[TermHit]:
    """Находит слова, которые LLM должен переводить с оглядкой на контекст."""
    lowered = text.lower()
    hits: list[TermHit] = []
    for term, (meaning, note) in GLOSSARY.items():
        if re.search(rf"\b{re.escape(term)}\w*\b", lowered):
            hits.append(TermHit(term=term, meaning=meaning, note=note))
    return hits


def build_llm_prompt(text: str) -> str:
    """Промпт для перевода на современный русский с глоссарием."""
    hits = find_archaic_terms(text)
    hints = "\n".join(f"- {hit.term}: {hit.meaning} ({hit.note})" for hit in hits)
    return (
        "Переведи фрагмент исторического закона на современный русский язык.\n"
        "Сохрани юридический смысл и порядок фактов, ничего не добавляй.\n"
        "Имена, титулы и названия не переводи. Спорные места отметь.\n"
        "Верни JSON: {\"modern\": \"...\", \"glossary\": [{\"term\": \"...\", "
        "\"meaning\": \"...\"}], \"confidence\": 0.0}.\n\n"
        f"Подсказки по терминам:\n{hints or '- нет'}\n\n"
        f"Фрагмент:\n{text}"
    )
