"""Нормализация дореформенной орфографии для индекса. Оригинал не трогаем."""

from __future__ import annotations

import re

_TRANSLATION = str.maketrans(
    {
        "ѣ": "е",
        "Ѣ": "Е",
        "і": "и",
        "І": "И",
        "ѳ": "ф",
        "Ѳ": "Ф",
        "ѵ": "и",
        "Ѵ": "И",
        "ѫ": "у",
        "Ѫ": "У",
        "ѧ": "я",
        "Ѧ": "Я",
        "ѯ": "кс",
        "Ѯ": "КС",
        "ѱ": "пс",
        "Ѱ": "ПС",
        "ѕ": "з",
        "Ѕ": "З",
        "ѡ": "о",
        "Ѡ": "О",
        "ѥ": "е",
        "Ѥ": "Е",
        "ѩ": "я",
        "Ѩ": "Я",
        "ѭ": "ю",
        "Ѭ": "Ю",
    }
)

_INVISIBLE = {ord(ch): None for ch in "\u00ad\u200b\u200c\u200d\ufeff"}

# В «Госѵдарь» ѵ читается как «у», в грецизмах — как «и». Исключение важнее общего правила.
_GOSUDAR = re.compile(r"(?i)госѵдар")


def _fix_gosudar(match: re.Match[str]) -> str:
    word = match.group(0)
    if word.isupper():
        return "ГОСУДАР"
    return "Государ" if word[0].isupper() else "государ"


# Твёрдый знак убираем только на конце слова, а не внутри («объявление»).
_HARD_SIGN = re.compile(r"[ъЪ](?=[\s.,;:!?)\]»\"'—–-]|$)")

# Перенос слова: «Вели-кія». Не трогаем «кто-то», «Санкт-Петербург», «по-русски».
_HYPHEN_BREAK = re.compile(
    r"(?<=[А-Яа-яЁёѢѣІіѲѳѴѵ])-[ \t]*(?:\n[ \t]*)?"
    r"(?=[а-яёѣіѳѵ])(?!(?:то|либо|нибудь|таки|ка|русски|немецки|английски|французски)\b)"
)


def dehyphenate(text: str) -> str:
    return _HYPHEN_BREAK.sub("", text)


def normalize_old_orthography(text: str) -> str:
    text = text.translate(_INVISIBLE)
    text = _GOSUDAR.sub(_fix_gosudar, text)
    text = text.translate(_TRANSLATION)
    text = _HARD_SIGN.sub("", text)
    return text


def normalize_for_index(text: str) -> str:
    """Мягкая нормализация: невидимые символы, переносы, регистр, ё, пробелы."""
    text = text.translate(_INVISIBLE)
    text = dehyphenate(text)
    text = normalize_old_orthography(text)
    text = text.replace("ё", "е").replace("Ё", "Е").lower()
    return re.sub(r"\s+", " ", text).strip()
