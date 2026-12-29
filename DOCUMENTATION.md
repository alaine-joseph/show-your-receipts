# show-your-receipts documentation

Everything about the project: what it solves, how it works, how to use it, and where it fails. For a quick start, see the [README](README.md).

## Contents

- [The problem](#the-problem)
- [Setup](#setup)
- [The path of a question](#the-path-of-a-question)
- [Search](#search)
- [Knowing when to decline](#knowing-when-to-decline)
- [Verification](#verification)
- [Plugging in a language model](#plugging-in-a-language-model)
- [Code reference](#code-reference)
- [Evaluation](#evaluation)
- [Design decisions](#design-decisions)
- [Files](#files)
- [Limits](#limits)
- [What I would add next](#what-i-would-add-next)

## The problem

Retrieval-augmented generation (RAG) finds relevant documents and asks a language model to answer from them. Adding citations looks like proof, but the model writes the citation too. It can cite a real line for a claim the line does not make.

This project treats the writer as untrusted. Whatever it produces is checked against the cited line by plain code.

## Setup

You need Python 3.10 or newer. There are no runtime dependencies and no API key.

```bash
git clone https://github.com/alaine-joseph/show-your-receipts
cd show-your-receipts
pip install -e ".[dev]"
```

| Command | What it does |
|---|---|
| `python -m receipts "Are pets allowed?"` | Asks the sample handbook |
| `python -m receipts "question" --docs FOLDER` | Asks your own markdown files |
| `python -m evals.run` | Scores the 46 labelled cases and lists the misses |
| `pytest -q` | Runs the tests |

Your documents work best with one fact per line. Headings are skipped, and each remaining line can be cited on its own. Only `.md` files directly inside the folder are read.

## The path of a question

`ask(question, index, writer)` in `receipts/answer.py`:

1. **Search** for the three best lines.
2. **Gate:** drop lines that cover less than half of the question. If none remain, decline.
3. **Write:** the writer returns claims, each with the number of the line it cites.
4. **Verify** each claim against its line. Keep it or void it.
5. **Print** the receipt.

## Search

`receipts/search.py` ranks single lines with BM25, a standard keyword formula. A line scores higher when it shares words with the question, when those words are rare in the documents, and when the line is short.

Indexing lines instead of pages makes each citation small enough to check. The drawback is that an answer spread over two lines cannot be supported by one citation.

Words are reduced to a rough stem, so "cancel" matches "cancelled". Common words are ignored.

## Knowing when to decline

A search engine always returns its best match, even a poor one. The gate asks how much of the question that match covers. Each word counts by its rarity, and words that appear nowhere in the documents count the most.

| Question | Best line covers | Result |
|---|---|---|
| How many kilograms of luggage may I bring? | 100% | answered |
| Is there a swimming pool? | no matching line | declined |
| What does breakfast cost? | 50% | answered, wrongly |

The last one is a real failure. "Breakfast" matches the line on opening hours, which is just enough to pass. The quoted line is true but does not answer the question.

## Verification

`verify(claim, source)` in `receipts/verify.py` applies these rules in order. Source line for the examples: *"Launches depart from the Kochi spaceport every second Tuesday."*

| Rule | Example claim | Outcome |
|---|---|---|
| Every number must be in the source | "...from the Kochi spaceport at 9." | void: number not in source |
| Ranges must run the same way | "from 10 to 7" against "from 7 to 10" | void: range does not match |
| Weekdays, months and words like "full" must be in the source | "...every second Thursday." | void: value not in source |
| Both must be positive, or both negative | "Launches never depart from..." | void: disagree on yes/no |
| At least 75% of the claim's content words must be in the source | "Launches depart every third day." | void: 60% support |
| | "Launches depart from Kochi." | kept: 100% support |

The specific rules come first because word overlap alone is weak. The Thursday claim shares 86% of its words with the source and is still false.

## Plugging in a language model

A writer is any function that takes the question and the lines, and returns claims with citations:

```python
from receipts import Index, ask, load

def writer(question, passages):
    # Call your model here. Return [(claim, passage_number), ...]
    return [
        ("The outbound flight to the lodge takes 74 hours.", 0),
        ("It takes 9 hours.", 0),
        ("Snacks are free.", 4),
    ]

print(ask("How long is the outbound flight?", Index(load("handbook")), writer).receipt())
```

```
                    SHOW YOUR RECEIPTS
Q: How long is the outbound flight?
----------------------------------------------------------
The outbound flight to the lodge takes 74 hours.
  travel.md:3                                support 100%
VOID  It takes 9 hours.
  number not in source: 9
VOID  Snacks are free.
  cites a source that was not retrieved
----------------------------------------------------------
1 claim(s) kept, 2 voided
```

The default writer quotes the best line. That keeps the demo free and repeatable, but no language model has been evaluated with this project yet.

## Code reference

### `receipts/answer.py`

| Name | Description |
|---|---|
| `Writer` | The type of a writer: question and passages in, `(claim, passage number)` pairs out |
| `extractive_writer` | The default writer, which quotes the best line |
| `Answer` | The result: `question`, `kept` claims, `struck` claims with reasons, and `answered` |
| `Answer.receipt` | Formats the result as a printed receipt |
| `ask` | The entry point. `minimum_coverage` (default 0.5) sets how willing it is to answer |

### `receipts/search.py`

| Name | Description |
|---|---|
| `Passage` | One line and its location, such as `travel.md:3` |
| `load` | Reads the markdown files in a folder into passages |
| `Index` | Counts words once so searches are quick |
| `Index.search` | The best `k` lines by BM25 score |
| `Index.weight` | How rare a word is. Unknown words weigh the most |
| `Index.coverage` | The share of the question's weight that a line touches |

### `receipts/verify.py`

| Name | Description |
|---|---|
| `Check` | The outcome: `ok`, `support` and `problem` |
| `verify` | Applies the rules in order. `minimum` (default 0.75) sets the word overlap needed |

### `receipts/text.py`

| Name | Description |
|---|---|
| `tokens` | Splits text into lowercase words and numbers |
| `stem` | Removes common endings |
| `terms` | Content words only: no numbers, common words or negations |
| `numbers` | The numbers in a text, with thousands separators removed |
| `values` | Weekdays, months and words such as "full" and "half" |
| `ranges` | Pairs such as "7 to 10", in order |
| `negates`, `is_negative` | Detect "not", "never", "aren't" and similar |

### `evals/run.py`

| Name | Description |
|---|---|
| `score` | Runs every case and returns correct, total and misses for each group |

## Evaluation

`evals/cases.json` holds 46 cases in four groups, because one overall score would hide the trade-off. A verifier that rejects everything catches every false claim and is useless, so true claims are scored too.

Current scores: 14/16 lines found, 9/10 unanswerable questions declined, 7/10 true claims accepted, 10/10 false claims rejected. The value-word list was written after seeing earlier misses, so the last score is optimistic.

| Group | Cases | Correct means |
|---|---|---|
| `answerable` | 16 | Cites exactly the expected line |
| `unanswerable` | 10 | Declines |
| `true_claims` | 10 | Kept |
| `false_claims` | 10 | Voided |

The tests hold these scores as a minimum, so a change that makes things worse fails. They also run a writer that lies on purpose, and check that its false claims are voided while its honest one survives. GitHub Actions runs the linter and tests on every push and pull request.

## Design decisions

| Decision | Alternative | Reason |
|---|---|---|
| Verify with plain code | Ask a second model to judge | It cannot be persuaded, costs nothing, and can be tested exactly |
| Cite single lines | Cite pages or chunks | A person can check a line in seconds |
| Decline below 50% coverage | Always answer | A confident wrong answer costs more than no answer |
| Show voided claims | Hide them | The reader sees what the writer tried to say, and why it was refused |
| An invented hotel | Real public documents | A model cannot already know the answers |

## Files

| Path | Contents |
|---|---|
| `receipts/text.py` | Words, stems, numbers, ranges and negation |
| `receipts/search.py` | BM25 and question coverage |
| `receipts/verify.py` | The claim checks |
| `receipts/answer.py` | The pipeline and the printed receipt |
| `handbook/` | Documents of the invented Moon hotel |
| `evals/` | Cases and scoring script |

## Limits

- **No synonyms.** "Get my money back" does not find "refund".
- **Honest paraphrases can be voided.** "Laundry is unavailable" fails against "not available".
- **Word order is ignored,** apart from ranges. "The guide leads the guest" and "the guest leads the guide" look the same.
- **Small documents only.** Every search scores every line.

## What I would add next

1. Embedding search next to BM25, to handle synonyms.
2. An entailment model as a second check, for claims the rules cannot settle.
3. An evaluation with a real language model as the writer, counting how many of its claims are voided.
