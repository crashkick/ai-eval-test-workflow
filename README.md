# AI Evaluation Harness: Claims Triage

A small, dependency-free harness for answering a product question that matters before any AI feature ships:
**how often is it wrong, and what does it cost when it is?**

It evaluates an AI feature that routes insurance claims to one of three paths:

| Route | Meaning |
|---|---|
| `auto_approve` | Clear, documented, low-severity. Safe to process with no human touch. |
| `needs_info` | Key facts or documents are missing. A human should request them. |
| `escalate` | Injuries, disputed liability, attorney involvement, or fraud signals. |

All 36 cases in `data/claims.jsonl` are **synthetic**. No real customer or employer data is used.

## Quick start

You need Python 3 (tested on 3.13). No other installs are needed for the baseline.

```bash
git clone https://github.com/crashkick/ai-eval-test-workflow
cd ai-eval-test-workflow
python3 -m unittest discover -s tests              # expect: OK (8 tests)
python3 -m evalharness.evaluate --model baseline   # prints a summary line
```

Then open `results/keyword-baseline.md`. That report is the output to read:

1. **Unsafe auto-approvals**: claims that needed a human but were approved. Watch this one first.
2. **Over-escalation**: safe claims that were sent to a human anyway.
3. **Confidence table**: automation rate versus bad approvals at each cutoff.
4. **Failures table**: every wrong answer, with the model's reason.

To add your own cases, append lines to `data/claims.jsonl`:

```json
{"id":"C037","text":"Describe the claim here.","expected":"auto_approve"}
```

`expected` must be `auto_approve`, `needs_info` or `escalate`. Use made-up cases only.
To see a release gate fail on purpose, add `--max-unsafe-rate 0.05` to the evaluate command.

## Why this exists

Accuracy alone hides the risk. A wrong answer in each direction costs something different:

- **Unsafe auto-approval**: a claim that needed a human gets approved. This is the costly error, so the harness measures it separately and can gate a release on it.
- **Over-escalation**: a safe claim goes to a human. This is lost efficiency, and it limits how "touchless" the product can be.
- **Confidence threshold sweep**: shows how many claims you can automate at each confidence cutoff, and how many bad approvals slip through. This is the data behind a "what threshold do we ship at?" decision.

## Run it

```bash
python -m evalharness.evaluate --model baseline           # no dependencies
python -m unittest discover -s tests                      # run the tests

# A release gate for CI: exits 1 if either limit is breached
python -m evalharness.evaluate --model baseline --min-accuracy 0.85 --max-unsafe-rate 0.05
```

Output goes to `results/<model>.md` (readable report) and `results/<model>.json` (for further analysis).

### Test a real model

```bash
pip install anthropic
export ANTHROPIC_API_KEY=...        # your key
export EVAL_MODEL=<model name>      # optional override
python -m evalharness.evaluate --model llm
```

Any model with a `name` and `predict(text) -> Prediction` works; see `evalharness/models.py`.
Malformed model output is routed to a human (`needs_info`, confidence 0) and never auto-approved.
The LLM adapter has not been run against the live API in this repo, so check its first report by hand.

## What the baseline shows

The included `keyword-baseline` is deliberately naive, so there is something to learn from its report
(`results/keyword-baseline.md`):

- **75% accuracy looks fine, but 25% of claims that needed a human were auto-approved.** Four of the six are
  fraud and risk patterns that no keyword catches (a claim filed days after the policy started, a changed story,
  photos that don't match the account).
- **It over-escalates safe claims** because it ignores negation: "no injuries" still matches "injur".
- **Its confidence is uninformative**: every auto-approval is scored 0.6, so raising the threshold removes all
  automation instead of the bad approvals. A usable model needs confidence that tracks correctness.

## Limits

- 36 cases is a demo set, enough to show the method but not to claim real-world accuracy. A production
  evaluation needs hundreds of cases labeled by claims experts, plus a fresh holdout set.
- Labels are one reasonable reading of each claim. Real claims teams would disagree on some, so measure
  inter-annotator agreement before trusting a score.
- The metrics here are the start of an evaluation plan, not the whole thing. Next steps would be
  slicing by claim type, checking rationale quality, and tracking drift after launch.
