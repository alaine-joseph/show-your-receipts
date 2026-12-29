"""`python -m evals.run` prints the table used in the README, misses included."""

import json
from pathlib import Path

from receipts import Index, ask, load, verify

ROOT = Path(__file__).parent


def score() -> dict[str, tuple[int, int, list[str]]]:
    cases = json.loads((ROOT / "cases.json").read_text())
    index = Index(load(ROOT.parent / "handbook"))
    text = {p.source: p.text for p in index.passages}
    misses: dict[str, list[str]] = {k: [] for k in cases}
    for question, source in cases["answerable"]:
        got = [p.source for _, p, _ in ask(question, index).kept]
        if got != [source]:
            misses["answerable"].append(f"{question} wanted {source}, got {got or 'no answer'}")
    for question in cases["unanswerable"]:
        if (answer := ask(question, index)).answered:
            misses["unanswerable"].append(f"{question} answered with: {answer.kept[0][0]}")
    for kind, wanted in (("true_claims", True), ("false_claims", False)):
        for claim, source in cases[kind]:
            if (check := verify(claim, text[source])).ok is not wanted:
                misses[kind].append(f"{claim} ({check.problem or 'passed'})")
    return {k: (len(v) - len(misses[k]), len(v), misses[k]) for k, v in cases.items()}


if __name__ == "__main__":
    for name, (ok, total, missed) in score().items():
        print(f"{name:13} {ok}/{total}")
        for line in missed:
            print("   miss ", line)
