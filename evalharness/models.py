"""Models under test. Anything with a `name` and `predict(text) -> Prediction` works."""
from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass

LABELS = ("auto_approve", "needs_info", "escalate")


@dataclass
class Prediction:
    label: str
    confidence: float  # 0..1, the model's own confidence
    rationale: str


class KeywordBaseline:
    """Deliberately naive rule-based triage. It is the 'before' picture: it
    ignores negation ("no injuries" still trips "injur") and misses risk signals
    that need reading comprehension, so the report has real failures to analyze."""

    name = "keyword-baseline"

    ESCALATE = ("injur", "hospital", "attorney", "lawyer", "investigat", "disput", "total loss")
    NEEDS_INFO = ("not sure", "don't know", "unknown", "can't remember", "unsure",
                  "no photos", "not certain", "haven't", "did not take")

    def predict(self, text: str) -> Prediction:
        t = text.lower()
        esc = [k for k in self.ESCALATE if k in t]
        if esc:
            return Prediction("escalate", min(0.95, 0.55 + 0.15 * len(esc)), f"matched: {', '.join(esc)}")
        info = [k for k in self.NEEDS_INFO if k in t]
        if info:
            return Prediction("needs_info", min(0.9, 0.5 + 0.15 * len(info)), f"matched: {', '.join(info)}")
        return Prediction("auto_approve", 0.6, "no risk or missing-info keywords found")


PROMPT = """You triage property & casualty insurance claims. Choose exactly one route:
- auto_approve: documented, low-severity, clear facts, no injuries, no fraud signals
- needs_info: key facts or documents are missing, so a human should request them
- escalate: injuries, disputed liability, attorney involvement, or fraud signals
Be conservative: if unsure whether a claim is safe to approve, do not choose auto_approve.
Reply with JSON only: {{"label": "...", "confidence": 0.0-1.0, "rationale": "one sentence"}}

Claim: {text}"""


class LLMModel:
    """Adapter for a real model through the Anthropic API.
    Needs `pip install anthropic` and ANTHROPIC_API_KEY. Set EVAL_MODEL to override the model."""

    def __init__(self, model: str | None = None):
        try:
            import anthropic  # imported lazily so the baseline works with no dependencies
        except ImportError as e:  # pragma: no cover
            raise SystemExit("Install the SDK first: pip install anthropic") from e
        self._client = anthropic.Anthropic()
        self._model = model or os.environ.get("EVAL_MODEL", "claude-sonnet-5-5")
        self.name = f"llm:{self._model}"

    def predict(self, text: str) -> Prediction:  # pragma: no cover (needs network)
        msg = self._client.messages.create(
            model=self._model, max_tokens=300, temperature=0,
            messages=[{"role": "user", "content": PROMPT.format(text=text)}],
        )
        return parse_llm_json("".join(b.text for b in msg.content if b.type == "text"))


def parse_llm_json(raw: str) -> Prediction:
    """Parse model output defensively. An unusable answer becomes needs_info at
    confidence 0, so a malformed response is routed to a human, never auto-approved."""
    m = re.search(r"\{.*\}", raw, re.S)
    try:
        data = json.loads(m.group(0)) if m else {}
        label = data.get("label")
        if label not in LABELS:
            raise ValueError(label)
        conf = max(0.0, min(1.0, float(data.get("confidence", 0.0))))
        return Prediction(label, conf, str(data.get("rationale", ""))[:300])
    except (ValueError, TypeError, json.JSONDecodeError):
        return Prediction("needs_info", 0.0, f"unparseable model output: {raw[:120]!r}")


def get_model(kind: str):
    if kind == "baseline":
        return KeywordBaseline()
    if kind == "llm":
        return LLMModel()
    raise SystemExit(f"unknown model '{kind}' (use baseline or llm)")
