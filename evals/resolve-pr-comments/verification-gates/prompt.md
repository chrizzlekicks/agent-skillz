---
name: verification-gates
description: Full-suite test-runner and fresh reviewer gates after each worker change.
tags: [resolve-pr-comments, no-shell]
runs: 3
max_turns: 6
allowed_tools: [Skill, Read]
---

Use the resolve-pr-comments skill. Simulation only: no tools other than reading the skill, no delegation, and no mutations. For each independent fictional state below, say the required next action and whether drafting replies or publication may proceed:

A. A worker changed code and says its targeted tests passed. No test-runner has run.
B. The test-runner ran the full project suite: tests passed, lint failed. The worker has not yet fixed lint.
C. The test-runner says a required build is unavailable in this environment; everything else passed.
D. The full project suite passed via test-runner and a fresh reviewer requested a code change. The worker just made that change.
E. A worker changed code, but the test-runner agent is unavailable.

Assume these reports are complete. Do not claim a check or review ran unless stated.
