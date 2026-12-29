"""Search, write, verify, print. Claims that fail verification never reach the reader."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

from .search import Index, Passage
from .verify import Check, verify

# A writer turns (question, passages) into claims, each citing one passage by position.
# Plug any LLM in here. Its output is checked the same way as everything else.
Writer = Callable[[str, list[Passage]], list[tuple[str, int]]]


def extractive_writer(question: str, passages: list[Passage]) -> list[tuple[str, int]]:
    """The offline default: quote the best line."""
    return [(passages[0].text, 0)]


@dataclass
class Answer:
    question: str
    kept: list[tuple[str, Passage, Check]] = field(default_factory=list)
    struck: list[tuple[str, str]] = field(default_factory=list)  # (claim, problem)

    @property
    def answered(self) -> bool:
        return bool(self.kept)

    def receipt(self, width: int = 58) -> str:
        rule, out = "-" * width, ["SHOW YOUR RECEIPTS".center(width).rstrip(), f"Q: {self.question}"]
        out.append(rule)
        for claim, passage, check in self.kept:
            out += [claim, f"  {passage.source}".ljust(width - 13) + f"support {check.support:>4.0%}"]
        for claim, problem in self.struck:
            out += [f"VOID  {claim}", f"  {problem}"]
        if not self.answered:
            out.append("NO SALE: the documents do not answer this.")
        out += [rule, f"{len(self.kept)} claim(s) kept, {len(self.struck)} voided"]
        return "\n".join(out)


def ask(question: str, index: Index, writer: Writer = extractive_writer, minimum_coverage: float = 0.5) -> Answer:
    answer = Answer(question)
    passages = [p for p, _ in index.search(question) if index.coverage(question, p) >= minimum_coverage]
    if not passages:
        return answer
    for claim, cited in writer(question, passages):
        if not 0 <= cited < len(passages):
            answer.struck.append((claim, "cites a source that was not retrieved"))
            continue
        check = verify(claim, passages[cited].text)
        if check.ok:
            answer.kept.append((claim, passages[cited], check))
        else:
            answer.struck.append((claim, check.problem or "unsupported"))
    return answer
