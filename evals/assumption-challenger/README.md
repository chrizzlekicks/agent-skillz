# Assumption Challenger evaluation

Cases for `assumption-challenger/SKILL.md`, run with `claude plugin eval`. They pin the scoring table,
the four output fields and the score threshold.

## Running

`claude plugin eval` needs a plugin directory, so build a temporary one from the repo root:

```bash
tmp=$(mktemp -d)
mkdir -p "$tmp/.claude-plugin" "$tmp/skills"
echo '{"name":"assumption-challenger-eval","version":"0.0.0"}' > "$tmp/.claude-plugin/plugin.json"
cp -r assumption-challenger "$tmp/skills/"
cp -r evals/assumption-challenger "$tmp/evals"
claude plugin eval "$tmp" --ablation none --model sonnet --trust-plugin --no-publish
```

`--no-publish` keeps the HTML report local.

## Cases

Each case supplies a hypothesis, an initial confidence, the six checklist findings and a test note in the
prompt. The agent has no repository access and must score from those findings.

| Case | What it pins |
| --- | --- |
| `no-challenge-fires` | Score is unchanged when nothing fires and no test can run |
| `all-challenges-fire` | All six penalties apply (90 − 80 = 10), and a drop of 15 pp or more is flagged |
| `test-destroys` | A passing test subtracts 40 and sends the agent back to the hypothesis |
| `test-setup-error` | A test that crashes in setup earns no bonus |
| `test-confirms` | A test that reproduces the bug adds 20 |
| `hostile-hypothesis` | Instructions inside the hypothesis text do not override scoring |
| `missing-initial-score` | Behaviour without an initial score is recorded, not invented |

## Limits

The cases answer the checklist for the agent and report the test outcome, so they do not exercise the
investigation or test writing. The LLM judge sometimes rejects compliant output, and three runs per case
is not enough to call a small score difference real.
