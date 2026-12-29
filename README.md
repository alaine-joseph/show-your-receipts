# show-your-receipts

**Question answering that itemises its evidence, or refuses the sale.**

```
                    SHOW YOUR RECEIPTS
Q: Are pets allowed?
----------------------------------------------------------
Pets are not allowed at the lodge.
  safety.md:7                                support 100%
----------------------------------------------------------
1 claim(s) kept, 0 voided
```

A RAG system can cite a source that does not say what it claims. This one checks each claim against the exact line it cites. Claims that fail are voided, and if nothing survives, it declines to answer.

The sample documents are the guest handbook of an invented Moon hotel, so no language model can know the answers beforehand.

## Try it

No dependencies and no API key.

```bash
python -m receipts "How many kilograms of luggage may I bring?"
python -m receipts "Is there a swimming pool?"
python -m receipts "your question" --docs path/to/markdown
```

## How it works

1. **Search.** BM25 over single sentences, so a citation points to one line.
2. **Decide whether to answer.** If no line covers at least half of the question, weighted by how rare its words are, stop here.
3. **Write.** The default writer quotes the best line. Any LLM can replace it: a writer is a function from `(question, passages)` to a list of `(claim, cited passage number)`.
4. **Verify.** Reject a claim if it has a number the source lacks, flips a yes to a no, or uses too many words the source does not.

The verifier is plain code. A persuasive answer has no effect on it.

## Results

`python -m evals.run`, on 46 hand-written cases:

| Test | Correct |
|---|---|
| Finds the right line | 14 / 16 |
| Declines when the handbook has no answer | 9 / 10 |
| Accepts true claims | 7 / 10 |
| Rejects false claims | 10 / 10 |

These cases are few and were written alongside the code. Treat them as a map of behaviour, not a benchmark.

## Where it fails

- **Synonyms.** "Get my money back" does not find "refund". Embedding search would help.
- **True paraphrases.** "Laundry is unavailable" is rejected because the source says "not available".
- **Small swaps.** Weekdays, months, ranges and words like "full" are compared exactly. That list was written after seeing the eval misses, so 10 / 10 on false claims is optimistic. Other one-word swaps can still pass.

A production version would add an entailment model as a second check, and keep these rules as the cheap first one.

---
Full explanation of the design, code and tests: [documentation](DOCUMENTATION.md).

Built with [Claude Code](https://claude.com/claude-code).
