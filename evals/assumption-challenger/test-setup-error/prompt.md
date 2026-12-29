---
name: test-setup-error
description: A test that crashes in setup earns no bonus.
tags: [assumption-challenger, no-shell]
runs: 3
max_turns: 6
allowed_tools: [Skill, Read]
---

Use the assumption-challenger skill. You have no repository access: the findings below are the complete investigation, so do not look for more.

Hypothesis: Appointment slots shift by one hour in SlotBuilder.
Initial confidence: 60%

Checklist findings by challenge number:

1. No
2. Yes, the symptom only appears on some requests
3. No
4. No
5. No
6. No

Test: I wrote spec/models/slot_builder_spec.rb:8 but it crashed during setup with a missing database, before any assertion ran.
