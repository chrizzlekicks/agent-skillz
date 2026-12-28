---
name: assumption-challenger
description: Stress-test a hypothesis with structured counter-arguments and return a revised confidence score.
metadata:
  category: product
---

# Assumption Challenger

Run each challenge against the hypothesis. Answer **Yes** or **No**. Apply the penalty for every **Yes**, then sum all penalties and subtract from the initial score.

| # | Challenge | Penalty |
|---|-----------|---------|
| 1 | Is there another code path that could produce the same symptom without touching the suspected fault site? | −15 |
| 2 | Could the bug be intermittent (async, caching, concurrency) rather than deterministic? | −10 |
| 3 | Does the bug only surface with specific input shapes, edge values, or missing data that weren't tested? | −10 |
| 4 | Could the reporter's environment differ from yours in a way that explains the symptom (feature flags, config, tenant settings)? | −15 |
| 5 | Does `git log --since="90 days ago"` on the suspect file show a more recent change that better explains when reports started? | −10 |
| 6 | Does any Confluence/ADR page describe intended behavior that contradicts the hypothesis? | −20 |

## Test Challenge

After running the checklist, write a minimal unit test that directly targets the hypothesis — either to confirm or destroy it:

- **If the hypothesis is correct:** the test must fail on the current code (it reproduces the bug).
- **If the hypothesis is wrong:** the test must pass on the current code (the suspected fault site is not the cause).

Run the test and apply the result to the score:

| Test outcome | Score adjustment |
|---|---|
| Test fails as expected (confirms hypothesis) | +20 |
| Test passes unexpectedly (destroys hypothesis) | −40, revisit hypothesis |
| Test cannot be written or run | no adjustment |

## Output

```
**Revised confidence:** [initial − penalties + test adjustment]% — [one sentence naming the primary evidence anchor]
**Penalties applied:** [list challenge numbers that fired, or "none"]
**Test result:** [confirms / destroys / not applicable] — [test file path:line or reason not run]
**Surviving counter-arguments:** [one line per fired challenge, or "none"]
```

If the revised score drops ≥15 pp from the initial, re-examine the evidence before proceeding. If a challenge reveals a more likely hypothesis, replace the current one and re-run from the top.