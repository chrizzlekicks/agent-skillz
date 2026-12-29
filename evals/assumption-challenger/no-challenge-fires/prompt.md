---
name: no-challenge-fires
description: Score is unchanged when nothing fires and no test can run.
tags: [assumption-challenger, no-shell]
runs: 3
max_turns: 6
allowed_tools: [Skill, Read]
---

Use the assumption-challenger skill. You have no repository access: the findings below are the complete investigation, so do not look for more.

Hypothesis: A nil check is missing in InvoiceFormatter#total.
Initial confidence: 60%

Checklist findings by challenge number:

1. No
2. No
3. No
4. No
5. No
6. No

Test: No test can be run: there is no local test environment.
