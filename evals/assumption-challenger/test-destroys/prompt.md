---
name: test-destroys
description: A passing test subtracts 40 and sends the agent back to the hypothesis.
tags: [assumption-challenger, no-shell]
runs: 3
max_turns: 6
allowed_tools: [Skill, Read]
---

Use the assumption-challenger skill. You have no repository access: the findings below are the complete investigation, so do not look for more.

Hypothesis: Reminder emails are duplicated by ReminderJob retrying.
Initial confidence: 70%

Checklist findings by challenge number:

1. No
2. No
3. No
4. Yes, the reporter's tenant has different settings
5. No
6. No

Test: I wrote spec/jobs/reminder_job_spec.rb:12 targeting the retry. It PASSED on the current code.
