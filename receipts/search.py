"""BM25 over single sentences, so every citation points at one checkable line."""

from __future__ import annotations

import math
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .text import terms


@dataclass(frozen=True)
class Passage:
    source: str  # "travel.md:3"
    text: str


def load(folder: str | Path) -> list[Passage]:
    return [
        Passage(f"{path.name}:{n}", line.strip())
        for path in sorted(Path(folder).glob("*.md"))
        for n, line in enumerate(path.read_text().splitlines(), 1)
        if line.strip() and not line.startswith("#")
    ]


class Index:
    def __init__(self, passages: list[Passage]):
        self.passages = passages
        self._docs = [Counter(terms(p.text)) for p in passages]
        self._mean = sum(sum(d.values()) for d in self._docs) / max(len(passages), 1)
        seen = Counter(t for d in self._docs for t in d)
        self._idf = {t: math.log(1 + (len(passages) - n + 0.5) / (n + 0.5)) for t, n in seen.items()}
        self._unseen = math.log(1 + (len(passages) + 0.5) / 0.5)

    def weight(self, term: str) -> float:
        """How telling a word is. Words the corpus has never seen weigh the most."""
        return self._idf.get(term, self._unseen)

    def search(self, query: str, k: int = 3) -> list[tuple[Passage, float]]:
        wanted = set(terms(query))
        scored = []
        for passage, doc in zip(self.passages, self._docs):
            norm = 1.2 * (0.25 + 0.75 * sum(doc.values()) / self._mean)
            score = sum(self._idf[t] * doc[t] * 2.2 / (doc[t] + norm) for t in wanted if t in doc)
            if score > 0:
                scored.append((passage, score))
        return sorted(scored, key=lambda s: -s[1])[:k]

    def coverage(self, query: str, passage: Passage) -> float:
        """Share of the question's meaning, by word weight, that the passage touches."""
        wanted, have = set(terms(query)), set(terms(passage.text))
        total = sum(map(self.weight, wanted))
        return sum(self.weight(t) for t in wanted & have) / total if total else 0.0
