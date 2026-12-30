import unittest

from evalharness.metrics import accuracy, over_escalation_rate, threshold_sweep, unsafe_auto_rate
from evalharness.models import KeywordBaseline, parse_llm_json


def row(i, expected, predicted, conf=0.9):
    return {"id": i, "expected": expected, "predicted": predicted, "confidence": conf}


class MetricTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            row("a", "auto_approve", "auto_approve", 0.9),
            row("b", "auto_approve", "escalate"),            # over-escalation
            row("c", "escalate", "auto_approve", 0.6),       # unsafe approval
            row("d", "needs_info", "needs_info"),
        ]

    def test_accuracy(self):
        self.assertEqual(accuracy(self.rows), 0.5)

    def test_unsafe_rate_counts_only_risky_claims(self):
        rate, bad = unsafe_auto_rate(self.rows)
        self.assertEqual(rate, 0.5)  # 1 of 2 risky claims
        self.assertEqual([r["id"] for r in bad], ["c"])

    def test_over_escalation(self):
        self.assertEqual(over_escalation_rate(self.rows), 0.5)  # 1 of 2 safe claims

    def test_higher_threshold_removes_unsafe_approval(self):
        sweep = {t["threshold"]: t for t in threshold_sweep(self.rows)}
        self.assertEqual(sweep[0.5]["unsafe_approvals"], 1)
        self.assertEqual(sweep[0.7]["unsafe_approvals"], 0)
        self.assertEqual(sweep[0.7]["auto_approved"], 1)


class ModelTests(unittest.TestCase):
    def test_baseline_is_naive_about_negation(self):
        # Documented weakness: "no injuries" still matches "injur".
        self.assertEqual(KeywordBaseline().predict("Fender bender, no injuries.").label, "escalate")

    def test_malformed_llm_output_never_auto_approves(self):
        p = parse_llm_json("Sure! I would approve this one.")
        self.assertEqual((p.label, p.confidence), ("needs_info", 0.0))

    def test_llm_json_is_parsed_and_clamped(self):
        p = parse_llm_json('noise {"label": "escalate", "confidence": 7, "rationale": "attorney"} noise')
        self.assertEqual((p.label, p.confidence), ("escalate", 1.0))

    def test_invalid_label_is_rejected(self):
        self.assertEqual(parse_llm_json('{"label": "approve", "confidence": 0.9}').label, "needs_info")


if __name__ == "__main__":
    unittest.main()
