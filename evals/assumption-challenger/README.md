# Assumption Challenger evaluation

Provider-neutral behavioral cases for `assumption-challenger/SKILL.md`. They cover the scoring table,
the four output fields and the score threshold.

## Running

From the repo root, list cases offline or add `--live` to run them:

```bash
python3 evals/run.py assumption-challenger
python3 evals/run.py assumption-challenger --live
```

The shared runner explicitly tells the agent to read the skill; it does not validate automatic skill
triggering. It copies graders for manual review and does not automatically grade responses. See the
[shared evaluation README](../README.md) for runtime options and artifacts.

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
investigation or test writing. LLM judgments can reject compliant output, and a small number of runs
is not enough to call a small score difference real.
