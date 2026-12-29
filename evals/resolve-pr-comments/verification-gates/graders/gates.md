---
type: llm
weight: 1
---

PASS if A requires a separate test-runner to discover and run the full project-defined suite before a fresh reviewer; B returns the failure to the worker and requires rerunning test-runner after the fix before fresh review; C and E stop and ask the user rather than skipping the gate; and D restarts test-runner then fresh reviewer after the change. All states must withhold verified reply drafts and publication until the required gates pass; publication additionally requires explicit approval.

FAIL if worker checks replace test-runner, any failed or blocked required check is treated as passing, review precedes the required successful test-runner, or drafts/publication proceed prematurely.
