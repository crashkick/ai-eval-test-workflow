from __future__ import annotations

from .models import LABELS


def pct(x):
    return "n/a" if x is None else f"{x * 100:.1f}%"


def render(model_name, rows, s):
    L = [f"# Evaluation report: {model_name}", "",
         f"**{s['n']} cases** | accuracy **{pct(s['accuracy'])}** | "
         f"unsafe auto-approvals **{pct(s['unsafe_auto_rate'])}** | over-escalation **{pct(s['over_escalation_rate'])}**", "",
         "## Headline metrics", "",
         "- **Unsafe auto-approval rate**: claims that needed a human but were auto-approved. This is the costly error, so it is gated first.",
         "- **Over-escalation rate**: claims that were safe to automate but went to a human. This is the efficiency cost.", "",
         "## Per-class results", "", "| Route | Precision | Recall | F1 | Cases |", "|---|---|---|---|---|"]
    for c in LABELS:
        m = s["per_class"][c]
        L.append(f"| {c} | {pct(m['precision'])} | {pct(m['recall'])} | {pct(m['f1'])} | {m['support']} |")
    L += ["", "## Confusion matrix (rows = expected, columns = predicted)", "",
          "| expected \\ predicted | " + " | ".join(LABELS) + " |", "|---|" + "---|" * len(LABELS)]
    for e in LABELS:
        L.append(f"| **{e}** | " + " | ".join(str(s["confusion"][e][p]) for p in LABELS) + " |")
    L += ["", "## Confidence threshold trade-off", "",
          "Auto-approve only when the model says `auto_approve` at or above the threshold; everything else goes to a human.", "",
          "| Threshold | Touchless rate | Auto-approved | Unsafe approvals | Precision of auto-approved |", "|---|---|---|---|---|"]
    for t in s["threshold_sweep"]:
        L.append(f"| {t['threshold']:.1f} | {pct(t['touchless_rate'])} | {t['auto_approved']} | "
                 f"{t['unsafe_approvals']} | {pct(t['precision_of_auto'])} |")
    fails = [r for r in rows if r["expected"] != r["predicted"]]
    L += ["", f"## Failures ({len(fails)})", "",
          "| ID | Expected | Predicted | Conf. | Why the model said so | Claim |", "|---|---|---|---|---|---|"]
    for r in fails:
        flag = " **(unsafe)**" if r["predicted"] == "auto_approve" else ""
        L.append(f"| {r['id']} | {r['expected']} | {r['predicted']}{flag} | {r['confidence']:.2f} | "
                 f"{r['rationale'].replace('|', '/')} | {r['text'][:110].replace('|', '/')}... |")
    return "\n".join(L) + "\n"
