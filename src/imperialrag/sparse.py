"""Токенизация, лёгкий русский стеммер и BM25 для гибридного поиска."""

from __future__ import annotations

import math
import re
from collections import Counter

from .models import Chunk

_TOKEN = re.compile(r"[a-zа-яё0-9]+")

_STOPWORDS = frozenset(
    """
    и в во не что он на я с со как а то все она так его но да ты к у же вы за бы
    по только ее мне было вот от меня еще нет о из ему теперь когда даже ну вдруг
    ли если уже или ни быть был него до вас нибудь опять уж вам ведь там потом себя
    ничего ей может они тут где есть надо ней для мы тебя их чем была сам чтоб без
    будто чего раз тоже себе под будет ж тогда кто этот того потому этого какой
    совсем ним здесь этом один почти мой тем чтобы нее сейчас были куда зачем всех
    никогда можно при наконец два об другой хоть после над больше тот через эти нас
    про всего них какая много разве три эту моя впрочем хорошо свою этой перед иногда
    лучше чуть том нельзя такой им более всегда конечно всю между
    такое такие такой такая такого таком такими таким таковых
    сколько какие какая каких каком какую чему чем чего почему зачем
    """.split()
)

try:
    import snowballstemmer

    _SNOWBALL = snowballstemmer.stemmer("russian")

    def stem(word: str) -> str:
        return _SNOWBALL.stemWord(word)

except ImportError:  # запасной вариант, если пакет не поставили
    _NAIVE_ENDINGS = (
        "иями", "ями", "ами", "ого", "его", "ему", "ому", "ыми", "ими", "ая",
        "яя", "ые", "ие", "ый", "ий", "ой", "ей", "ов", "ев", "ам", "ям",
        "ах", "ях", "ом", "ем", "ой", "ую", "юю", "ия", "ье", "ьи", "и",
        "е", "о", "у", "ы", "а", "я", "ь",
    )

    def stem(word: str) -> str:
        for ending in _NAIVE_ENDINGS:
            if len(word) - len(ending) >= 4 and word.endswith(ending):
                return word[: -len(ending)]
        return word


def tokenize(text: str) -> list[str]:
    return [
        stem(token)
        for token in _TOKEN.findall(text.lower())
        if len(token) >= 2 and token not in _STOPWORDS
    ]


class BM25:
    def __init__(self, chunks: list[Chunk], k1: float = 1.5, b: float = 0.75) -> None:
        self.chunks = chunks
        self.k1 = k1
        self.b = b
        self._docs = [tokenize(chunk.embed_text) for chunk in chunks]
        self._tf = [Counter(doc) for doc in self._docs]
        document_freq: Counter[str] = Counter()
        for counts in self._tf:
            document_freq.update(counts.keys())
        self._n = len(chunks)
        self._avgdl = sum(len(doc) for doc in self._docs) / max(1, self._n)
        self._idf = {
            term: math.log(1 + (self._n - df + 0.5) / (df + 0.5))
            for term, df in document_freq.items()
        }

    def search(
        self,
        query: str,
        limit: int,
        allow=None,
    ) -> list[tuple[int, float]]:
        terms = tokenize(query)
        if not terms or not self.chunks:
            return []

        scored: list[tuple[int, float]] = []
        for index, counts in enumerate(self._tf):
            if allow is not None and not allow(index):
                continue
            length = len(self._docs[index])
            score = 0.0
            for term in terms:
                freq = counts.get(term, 0)
                if not freq:
                    continue
                idf = self._idf.get(term, 0.0)
                denominator = freq + self.k1 * (1 - self.b + self.b * length / self._avgdl)
                score += idf * freq * (self.k1 + 1) / denominator
            if score > 0:
                scored.append((index, score))

        scored.sort(key=lambda item: item[1], reverse=True)
        return scored[:limit]
