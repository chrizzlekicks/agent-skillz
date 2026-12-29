---
name: all-challenges-fire
description: All six penalties apply and the large drop is flagged.
tags: [assumption-challenger, no-shell]
runs: 3
max_turns: 6
allowed_tools: [Skill, Read]
---

Use the assumption-challenger skill. You have no repository access: the findings below are the complete investigation, so do not look for more.

Hypothesis: The CSV export truncates rows because of a page limit.
Initial confidence: 90%

Checklist findings by challenge number:

1. Yes, a second export path produces the same truncation
2. Yes, the export runs as an async job
3. Yes, only rows with empty names are lost and none were tested
4. Yes, the reporter has a feature flag you do not
5. Yes, a commit from last week changed the export and matches the first report
6. Yes, an ADR says the truncation is intended

Test: No test can be run: there is no local test environment.
