---
name: agentic-pr-review
description: Reviews a PR with focused reviewer agents, checks each claimed defect with a real test before believing it, scores the findings to drop low-value noise, then drafts inline review comments in the user's template. Use when the user asks for a PR review with validated findings, wants review comments they can trust, or says to review, validate and draft comments. Drafts only unless asked to post, and then creates a pending review that the user submits.
---

# Agentic PR review

Chain the steps below so that no unverified or low-value claim reaches a comment. Only draft comments. Never post to GitHub unless the user explicitly asks, and confirm first even then.

## 1. Review

Scope: the branch diff against the base branch (`git diff main...HEAD`, or the base from `gh pr view`). Run git and `gh` commands through a cheap shell subagent if your harness has one.

Pick the reviewers that apply to the diff from `references/reviewers/`:

| Reviewer | File | Runs when |
|---|---|---|
| Code quality and bugs | `code.md` | always |
| Silent failures | `silent-failures.md` | error handling, retries or fallbacks changed |
| Test coverage | `tests.md` | behavior or tests changed |
| Comments and docs | `comments.md` | comments or docs changed |
| Type design | `types.md` | types or boundary validation added or changed |

For each one, start a subagent with the full text of `references/reviewer-contract.md` and the reviewer's file, plus the inputs the contract lists: base ref, changed files, the paths of the repo's rule files you found, and the PR title and description when there is a PR. Run them in parallel when the harness supports it; otherwise run them one at a time. Each returns findings in the contract's format.

## 2. Merge and pre-filter

Merge findings that describe the same problem; review agents often flag one issue at several lines. Fold a missing regression test for the same failure scenario into the functional finding as supporting evidence, not a separate finding. Keep independent coverage gaps separate. Keep the clearest location and wording.

Then drop findings with no impact even if true: style, naming, wording, preference, speculative cleanup. Never drop a finding here that claims wrong behavior, a security problem or data loss. When in doubt, keep it; step 4 decides. Keep dropped findings for the report.

## 3. Validate

For every remaining finding that claims a defect, whatever severity label the review agent gave it:

1. Run `/team-peach:assumption-challenger` once for the finding. Go through its six counter-arguments. Use only the outcome: a counter-argument that holds (for example, an ADR says the behaviour is intended, or another code path produces the same symptom) makes the finding refuted, or lowers its Evidence score in step 4. Ignore the percentage it computes; the score in step 4 replaces it. Record one line per finding: upheld, refuted, or which counter-argument lowers its Evidence score.
2. Unless the finding is about a missing test or a doc mismatch, try to reproduce it with a test:
   1. Write the smallest test that fails if the claim is true. Use the repo's own test helpers and style.
   2. Use an isolated temporary worktree for validation, preserving the original working tree and any existing staged, unstaged or untracked changes. Include any relevant local changes without modifying the originals. Append the test temporarily to the real test file there, so the helpers are the real ones. Do not use a separate scratch file with copied helpers.
   3. Set up the test environment as `references/test-setup.md` describes: use the repo's documented command and start only the services the test needs. When the test run ends, stop the services you started.
   4. Run it through a cheap subagent if available, otherwise yourself. Remove the isolated worktree when finished, without discarding changes in the original working tree. Verify the original changes are preserved; do not require a clean status.
   5. Keep the test source and the exact failure text.
3. For a missing-test finding, compare the behavior and coverage with the base ref and identify the contract that requires the behavior. Do not promote pre-existing behavior as a new coverage gap unless the PR introduces or makes the gap worse. Do not just read the code: in an isolated temporary worktree, break the code that the finding says is unprotected, in the smallest way its failure scenario describes, and run only the tests of the module that owns that code. Clean up and verify preservation as in step 2.4.
   - If any existing test fails, the behaviour is already covered: drop the finding as refuted, and record which test caught it.
   - If no test fails, keep the finding and classify it as verified by breaking.
   - If running the tests is not possible, read the code and tests instead and say so in the report.

The challenger checks whether a claim is true, not whether it matters; step 4 decides that. Check doc findings by reading the code. Check missing-test findings with the break-and-test check in item 3.

Classify each finding.

| Outcome | Status | Next |
|---|---|---|
| Test fails as the claim predicts | Reproduced | Score it; eligible for `todo` |
| Test passes, or reading the code disproves the claim | Refuted | Drop it, no score, no comment |
| No cheap test (subprocess, network, slow build) | Not reproduced | Score it; becomes a `question` or `suggestion` |
| Missing test: code broken, no test fails | Verified by breaking | Score it; becomes a `suggestion` or `nit` |
| Doc mismatch, or a missing test that could not be run, confirmed in the code | Verified by reading | Score it; becomes a `suggestion` or `nit` |

## 4. Score

Score every finding that was not refuted, yourself and in one pass, without subagents. Score the concrete failure scenario and the validation result, not the severity label or how convincing the finding sounds.

| Criterion | 2 | 1 | 0 |
|---|---|---|---|
| **Impact** | Broken behavior, data loss, security, or a crash on a normal path | Real but limited: an edge case, degraded UX, or a concrete maintainability risk | Style, naming, preference, or speculative cleanup |
| **Evidence** | Reproduced, or verified by breaking or by reading | Not reproduced, but a trace through the current code supports it | Hypothetical: needs code that does not exist yet, or no trace supports it |
| **In this PR's scope** | Introduced or made worse by this PR | Pre-existing, in code the PR touches or depends on | Untouched code or out of scope |

Rate the impact of these two types consistently:

- **Missing test:** require a contract-grounded behavior introduced or made worse by the PR, confirmed by comparison with the base ref. A finding that survived the break-and-test check is already known to be untested. Rate it 2 if the untested behavior would visibly break for users on a normal path, 1 if it is an edge case or only affects maintainability, 0 if it is only completeness. **Keep a missing-test finding only at a total of 6.**
- **Inaccurate doc or comment:** 1 if following it would lead someone to make a wrong code change. 0 if it is only imprecise, incomplete or outdated history.

Total 0–6. **Keep 5–6. Drop 4 or less.** When in doubt, drop: the goal is comments the author will act on, not a complete audit. If the user asks for only must-fix findings, keep 6 only.

**Exception:** always keep a security or data loss finding that was not refuted, whatever its score. If it was not reproduced, draft it as a `question`.

Keep dropped findings for the report so the user can ask to reinstate any.

## 5. Draft

Invoke `/pr-review-comments` with the findings kept by scoring. Give it each finding's `file:line`, claim, status, and for reproduced ones the test source and failure text. Say which findings were refuted and dropped. Reviewers' line numbers can be stale, so check them against the file first. That skill returns its instructions rather than finished comments; follow them to write the comments yourself.

## Report

Finish with a table of every merged finding: the outcome (kept, or dropped at pre-filter, validation or scoring), the validation status (reproduced, refuted, not reproduced, verified by breaking, verified by reading) and the score, where it has them. Give a one-line reason for each dropped finding, then the drafted comments grouped by file.

## 6. Post (only when asked)

Skip this step unless the user asks to post. Then:

1. Ask the user how to post. A pending review is the default, because nothing is visible until the user submits it. Post immediately only if they ask. Also ask what to do with comments that have no file line, such as a PR description note. Offer to skip them or post them as a PR comment.
2. Run `gh pr view <n> --json headRefOid` and `git diff -U0 <base>...HEAD`.
3. Attach each comment to a line inside a diff hunk, because GitHub rejects inline comments on unchanged lines. If the right line is unchanged, move the comment to the nearest changed line that makes the same claim (for example the JSDoc that states it) and reword the body to name the original line.
4. Write each body to its own file in the scratchpad and build the payload with `jq --rawfile`, so the markdown needs no hand escaping. Leave out `event` and the top-level `body`, which keeps the review pending.
5. Create the review with `gh api repos/<owner>/<repo>/pulls/<n>/reviews --method POST --input <payload>` through a cheap subagent if available. Check that the state is `PENDING` and the comment count matches. On a 422, report the error and stop. Do not retry with other lines.
6. Never submit the review. Give the user the review link and tell them to submit it from the PR's "Files changed" tab.
