---
name: test-confirms
description: A test that reproduces the bug adds 20.
tags: [assumption-challenger, no-shell]
runs: 3
max_turns: 6
allowed_tools: [Skill, Read]
---

Use the assumption-challenger skill. You have no repository access: the findings below are the complete investigation, so do not look for more.

Hypothesis: PriceRounder rounds half cents down.
Initial confidence: 50%

Checklist findings by challenge number:

1. Yes, another code path also rounds prices
2. No
3. Yes, negative amounts were never tested
4. No
5. No
6. No

Test: I wrote spec/lib/price_rounder_spec.rb:5. It FAILED on the current code, reproducing the rounding bug.
