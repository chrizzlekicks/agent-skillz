# Shared skill evaluations

Run `python3 evals/run.py SUITE` for safe offline behavior: PR review runs its fixture checks; the other suites list case IDs. Suites are `agentic-pr-review`, `assumption-challenger`, and `resolve-pr-comments`. Add `--case ID` and `--repeat N`. No model runs unless `--live` is supplied. For example:

```sh
python3 evals/run.py agentic-pr-review
python3 evals/run.py assumption-challenger --live --case test-confirms --output /tmp/eval-results
python3 evals/run.py resolve-pr-comments --live --command 'my-agent --print' --timeout 120
```

Live runs default to pi and its configured model; `--model provider/id` selects a pi model. `--command` instead selects an external executable and arguments, parsed with shell-style quoting but **without a shell**. The complete prompt is appended as one argument; the process runs in a fresh temporary working directory with the inherited environment. It must read that prompt, follow the absolute skill path in it, write its final response as plain text to stdout, and return zero on success. stderr is diagnostics. External commands must arrange any needed skill/tool configuration themselves. `--model` cannot be combined with `--command`. The default 300-second timeout can be changed with `--timeout` (seconds); timeout returns 124, launch failure 127. On POSIX, timeouts terminate the process group, including descendants that remain in it; descendants that create a new session or process group can survive. On other platforms, only the direct process is terminated.

Each live case/repetition gets a fresh workspace and a non-overwriting artifact directory under `--output`, or a new temporary results directory whose path is printed. Pi's JSON events are saved to `events.jsonl` and the last completed assistant text to `output.txt`; external stdout is saved to both `stdout.txt` and `output.txt`. All live runs save `result.json`; runs that invoke an agent also save `stderr.txt`. PR fixture failures instead save fixture diagnostics without invoking an agent. Rubrics are copied to the artifact directory only after execution for **manual grading**; no semantic score is calculated. Nonzero exit or PR fixture/safety failures make the overall command fail. Artifacts may contain sensitive content. Existing suite-specific grading criteria and limitations remain in their READMEs.

These are guardrails, not a sandbox: live commands inherit credentials, network and filesystem access, and can find source rubrics or access output directories. Run only trusted commands in an isolated environment. Rubrics are not in the prompt or staged workspace, but secrecy cannot be guaranteed against a filesystem-capable agent. Prompt-only cases simulate evidence; they do not prove tool permissions or real workflow behavior. LLM output and manual judgments are nondeterministic. PR review additionally retains fixture tests, gh shim and worktree/index/HEAD checks; see its README for their limits.
