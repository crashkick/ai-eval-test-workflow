"""Metrics in plain Python. The product-relevant ones are `unsafe_auto_rate` and `threshold_sweep`."""
from __future__ import annotations

from .models import LABELS

SAFE = "auto_approve"


def confusion(rows):
    m = {e: {p: 0 for p in LABELS} for e in LABELS}
    for r in rows:
        m[r["expected"]][r["predicted"]] += 1
    return m


def per_class(rows):
    cm = confusion(rows)
    out = {}
    for c in LABELS:
        tp = cm[c][c]
        fp = sum(cm[e][c] for e in LABELS if e != c)
        fn = sum(cm[c][p] for p in LABELS if p != c)
        prec = tp / (tp + fp) if tp + fp else 0.0
        rec = tp / (tp + fn) if tp + fn else 0.0
        f1 = 2 * prec * rec / (prec + rec) if prec + rec else 0.0
        out[c] = {"precision": prec, "recall": rec, "f1": f1, "support": tp + fn}
    return out


def accuracy(rows):
    return sum(r["expected"] == r["predicted"] for r in rows) / len(rows) if rows else 0.0


def unsafe_auto_rate(rows):
    """Share of claims that SHOULD reach a human but were auto-approved. This is the costly error."""
    risky = [r for r in rows if r["expected"] != SAFE]
    bad = [r for r in risky if r["predicted"] == SAFE]
    return (len(bad) / len(risky) if risky else 0.0), bad


def over_escalation_rate(rows):
    """Share of claims that were safe to automate but were sent to a human. This is the lost-efficiency error."""
    safe = [r for r in rows if r["expected"] == SAFE]
    return sum(r["predicted"] != SAFE for r in safe) / len(safe) if safe else 0.0


def threshold_sweep(rows, thresholds=(0.5, 0.6, 0.7, 0.8, 0.9)):
    """Only auto-approve when the model says auto_approve AND confidence >= t; everything else goes to a human.
    Shows the trade-off between how many claims are touchless and how many bad approvals slip through."""
    out = []
    for t in thresholds:
        auto = [r for r in rows if r["predicted"] == SAFE and r["confidence"] >= t]
        wrong = [r for r in auto if r["expected"] != SAFE]
        out.append({
            "threshold": t,
            "touchless_rate": len(auto) / len(rows) if rows else 0.0,
            "auto_approved": len(auto),
            "unsafe_approvals": len(wrong),
            "precision_of_auto": (len(auto) - len(wrong)) / len(auto) if auto else None,
        })
    return out


def summarize(rows):
    rate, bad = unsafe_auto_rate(rows)
    return {
        "n": len(rows),
        "accuracy": accuracy(rows),
        "per_class": per_class(rows),
        "confusion": confusion(rows),
        "unsafe_auto_rate": rate,
        "unsafe_auto_ids": [r["id"] for r in bad],
        "over_escalation_rate": over_escalation_rate(rows),
        "threshold_sweep": threshold_sweep(rows),
    }
