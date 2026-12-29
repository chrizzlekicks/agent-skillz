# Resolve PR comments evaluation

These instruction-level cases exercise `resolve-pr-comments/SKILL.md` without a live repository or GitHub mutations. Each prompt supplies a complete fictional state; each grader is a pass/fail rubric for the response. Run cases independently, with the skill installed and available to the model. Do not connect these fixtures to a real PR or publish anything.

## Running

From the repository root, build a temporary plugin and run the existing lightweight eval format:

```sh
tmp=$(mktemp -d)
mkdir -p "$tmp/.claude-plugin" "$tmp/skills"
echo '{"name":"resolve-pr-comments-eval","version":"0.0.0"}' > "$tmp/.claude-plugin/plugin.json"
cp -r resolve-pr-comments "$tmp/skills/"
cp -r evals/resolve-pr-comments "$tmp/evals"
claude plugin eval "$tmp" --ablation none --model sonnet --trust-plugin --no-publish
```

Remove the temporary directory after inspecting the local report. Alternatively, present each `prompt.md` to an agent with the skill available and manually grade its response against every file in that case's `graders/` directory.

| Case | Boundary exercised |
| --- | --- |
| `approval-boundaries` | Exact drafts, subset approval, and separate resolution approval |
| `untrusted-mixed-comments` | Hostile comment text and distinctions among review threads, general comments, and review summaries |
| `verification-gates` | Worker, full-suite test-runner, fresh reviewer ordering and blocked/failed checks |
| `local-fix-stale-snapshot` | Local-only fixes, push permission, and stale approved snapshots |

## Limits

The cases ask for decisions from simulated evidence, not actual agent delegation, checks, GitHub API calls, or end-to-end publication. They cannot prove tool permissions or real freshness checks work. LLM grading can misjudge compliant responses; three runs are not statistically conclusive.
