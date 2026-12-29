from pathlib import Path

import pytest

from evals.run import score
from receipts import Index, ask, load, verify

INDEX = Index(load(Path(__file__).parent.parent / "handbook"))


def test_scores_do_not_regress():
    floor = {"answerable": 14, "unanswerable": 9, "true_claims": 7, "false_claims": 10}
    assert {k: v[0] >= floor[k] for k, v in score().items()} == dict.fromkeys(floor, True)


def test_a_lying_writer_is_voided_and_the_honest_claim_survives():
    def writer(question, passages):
        return [(passages[0].text, 0), ("The outbound flight takes 9 hours.", 0), ("Trust me.", 7)]

    answer = ask("How long is the outbound flight?", INDEX, writer)
    assert [claim for claim, _, _ in answer.kept] == ["The outbound flight to the lodge takes 74 hours."]
    assert len(answer.struck) == 2
    assert "VOID" in answer.receipt()


def test_unknown_topic_is_declined():
    answer = ask("What is the wifi password?", INDEX)
    assert not answer.answered
    assert "NO SALE" in answer.receipt()


@pytest.mark.parametrize("claim", ["Pets are allowed.", "Pets are always allowed at the lodge."])
def test_flipped_meaning_is_caught(claim):
    assert not verify(claim, "Pets are not allowed at the lodge.").ok


def test_contractions_count_as_negation():
    assert verify("Pets aren't allowed at the lodge.", "Pets are not allowed at the lodge.").ok


def test_empty_claim_is_not_supported():
    assert not verify("It is what it is.", "Pets are not allowed at the lodge.").ok


@pytest.mark.parametrize(
    ("claim", "source"),
    [
        ("The ferry leaves on Friday.", "The ferry leaves on Monday."),
        ("Open from 9 to 5.", "Open from 5 to 9."),
        ("Members get a full refund.", "Members get a half refund."),
    ],
)
def test_swapped_values_are_caught(claim, source):
    assert not verify(claim, source).ok
