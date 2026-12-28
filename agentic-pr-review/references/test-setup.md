# Test setup

Read this before running the reproduction test in step 3.

1. **Find the repo's own way to run tests.** Check `README`, `CONTRIBUTING`, `Makefile` or `justfile`, the repo's agent rule files (`CLAUDE.md`, `AGENTS.md`), and the CI config. Use the documented command; do not invent one.
2. **Start only what the tests need.** Prefer the repo's script or compose file. Record what you started, and stop only what you started when you are done. Do not remove containers or volumes you did not create.
3. **A setup failure is not a test result.** If the first run fails because a service is down, a migration is missing or an env var is unset, fix the setup and rerun. Only a run that reached the test counts as reproduced or refuted.
4. **Know when to stop.** If the tests need production access, secrets, or setup too heavy for one finding, do not attempt it. Mark the finding as not reproduced and say what was missing.
5. **Report the commands.** Keep the setup commands and the exact test command in the finding's validation record, so the user can rerun them.
