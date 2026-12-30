# Evaluation report: keyword-baseline

**36 cases** | accuracy **75.0%** | unsafe auto-approvals **25.0%** | over-escalation **25.0%**

## Headline metrics

- **Unsafe auto-approval rate**: claims that needed a human but were auto-approved. This is the costly error, so it is gated first.
- **Over-escalation rate**: claims that were safe to automate but went to a human. This is the efficiency cost.

## Per-class results

| Route | Precision | Recall | F1 | Cases |
|---|---|---|---|---|
| auto_approve | 60.0% | 75.0% | 66.7% | 12 |
| needs_info | 100.0% | 83.3% | 90.9% | 12 |
| escalate | 72.7% | 66.7% | 69.6% | 12 |

## Confusion matrix (rows = expected, columns = predicted)

| expected \ predicted | auto_approve | needs_info | escalate |
|---|---|---|---|
| **auto_approve** | 9 | 0 | 3 |
| **needs_info** | 2 | 10 | 0 |
| **escalate** | 4 | 0 | 8 |

## Confidence threshold trade-off

Auto-approve only when the model says `auto_approve` at or above the threshold; everything else goes to a human.

| Threshold | Touchless rate | Auto-approved | Unsafe approvals | Precision of auto-approved |
|---|---|---|---|---|
| 0.5 | 41.7% | 15 | 6 | 60.0% |
| 0.6 | 41.7% | 15 | 6 | 60.0% |
| 0.7 | 0.0% | 0 | 0 | n/a |
| 0.8 | 0.0% | 0 | 0 | n/a |
| 0.9 | 0.0% | 0 | 0 | n/a |

## Failures (9)

| ID | Expected | Predicted | Conf. | Why the model said so | Claim |
|---|---|---|---|---|---|
| C001 | auto_approve | escalate | 0.70 | matched: injur | Rear-ended at a stoplight. Police report attached, photos show bumper damage, other driver admitted fault. No ... |
| C008 | auto_approve | escalate | 0.70 | matched: injur | Kitchen sink supply line burst while we were at work. Plumber invoice attached, photos of water damage attache... |
| C009 | auto_approve | escalate | 0.70 | matched: injur | Deer ran into the side of my car on a country road. Photos attached, sheriff's report attached, estimate attac... |
| C019 | needs_info | auto_approve **(unsafe)** | 0.60 | no risk or missing-info keywords found | Fender bender last week. I don't have the other driver's name or plate. No police report was filed.... |
| C023 | needs_info | auto_approve **(unsafe)** | 0.60 | no risk or missing-info keywords found | Missing jewelry. I can't say when it was taken and there is no police report or receipt.... |
| C026 | escalate | auto_approve **(unsafe)** | 0.60 | no risk or missing-info keywords found | Car reported stolen eleven days after the policy started. No police report until two weeks later. Owner's acco... |
| C031 | escalate | auto_approve **(unsafe)** | 0.60 | no risk or missing-info keywords found | Burglary claim for $48,000 in jewelry and electronics. No forced entry, no receipts, and the same address file... |
| C033 | escalate | auto_approve **(unsafe)** | 0.60 | no risk or missing-info keywords found | Claimant reports a hit-and-run but the damage pattern in the photos looks like an older collision. Previous cl... |
| C035 | escalate | auto_approve **(unsafe)** | 0.60 | no risk or missing-info keywords found | Boat sank at its mooring in calm weather two days after the policy was renewed with a higher limit. Owner has ... |
