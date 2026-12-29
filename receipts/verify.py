"""Check a claim against the line it cites. No model involved, so it cannot be talked round."""

from __future__ import annotations

from dataclasses import dataclass

from .text import is_negative, numbers, ranges, terms, values


@dataclass(frozen=True)
class Check:
    ok: bool
    support: float  # share of the claim's content words found in the source
    problem: str | None = None


def verify(claim: str, source: str, minimum: float = 0.75) -> Check:
    claimed, known = set(terms(claim)), set(terms(source))
    support = len(claimed & known) / len(claimed) if claimed else 0.0
    if extra := numbers(claim) - numbers(source):
        return Check(False, support, f"number not in source: {', '.join(sorted(extra))}")
    if ranges(claim) - ranges(source):
        return Check(False, support, "range does not match the source")
    if extra := values(claim) - values(source):
        return Check(False, support, f"value not in source: {', '.join(sorted(extra))}")
    if is_negative(claim) != is_negative(source):
        return Check(False, support, "claim and source disagree on yes/no")
    if support < minimum:
        return Check(False, support, f"not in source: {', '.join(sorted(claimed - known))}")
    return Check(True, support)
