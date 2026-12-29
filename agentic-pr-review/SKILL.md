---
name: agentic-pr-review
description: Reviews a PR with focused reviewer agents, checks each claimed defect with a real test before believing it, drops findings that are refuted, unconfirmed or inconsequential, then drafts inline review comments in the user's template. Use when the user asks for a PR review with validated findings, wants review comments they can trust, or says to review, validate and draft comments. Drafts only unless asked to post, and then creates a pending review that the user submits.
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

For each one, start a subagent with the full text of `references/reviewer-contract.md` and the reviewer's file, plus the inputs the contract lists: base ref, changed files, the paths of the repo's rule files you found, and the PR title and full description when there is a PR. Run them in parallel when the harness supports it; otherwise run them one at a time. Each returns findings in the contract's format.

## 2. Merge

Merge findings that one code change would fix. Keep the strongest scenario and clearest location; fold the rest in as evidence. A weakened test or coverage gap protecting against the same reported functional root cause is supporting evidence, not a separate comment; preserve any required test repair in the merged finding. Keep independently grounded coverage gaps.

Then drop findings with no consequence, as step 4 defines it, so they are not tested. When in doubt, keep the finding.

## 3. Validate

For every remaining finding that claims a defect, whatever severity label the review agent gave it, verify that the reviewed diff introduces or worsens the claimed issue. For functional defect claims, compare with the base ref where needed; a reproduced pre-existing failure alone is not enough. For coverage gaps or doc mismatches, show that the diff introduced or worsened the gap or mismatch.

1. Run the `assumption-challenger` skill (`../assumption-challenger/SKILL.md`, relative to this skill's directory) once for the finding. Go through its six counter-arguments. Use only the outcome: a counter-argument that holds (for example, an ADR says the behaviour is intended, or another code path produces the same symptom) makes the finding refuted. Ignore the percentage it computes. Write down the six answers for each finding before testing it.
2. Unless the finding is about a missing test or a doc mismatch, try to reproduce it with a test:
   1. Write the smallest test that fails if the claim is true. Use the repo's own test helpers and style.
   2. Append it temporarily to the real test file, so the helpers are the real ones. Do not use a separate scratch file with copied helpers.
   3. Run it through a cheap subagent if available, otherwise yourself. Then restore the file with `git checkout -- <file>` (or delete a new file) and confirm `git status --short` is empty.
   4. Keep the test source and the exact failure text.
3. For a missing-test finding, check it against the base ref: only a gap this PR introduces or makes worse counts. It need not reproduce a current bug, but must show a supported contract, a plausible regression and why existing tests miss it. A surviving mutation alone does not establish that the diff introduced or worsened the gap. Do not just read the code. Break the code the finding says is unprotected, in the smallest way its failure scenario describes, and run only the tests of the module that owns that code. Restore the file as in step 2.3.
   - If any existing test fails, the behaviour is already covered: drop the finding as refuted, and record which test caught it.
   - If no test fails, keep the finding and classify it as verified by breaking.
   - If running the tests is not possible, read the code and tests instead and say so in the report.

Give each finding a status: reproduced, verified by breaking, verified by reading, refuted or not confirmed.

## 4. Filter

Drop a finding only for one of these reasons, and name it in the report:

- **Refuted:** a test or the code disproves it.
- **Already settled:** a resolved review thread on the PR covers it.
- **No consequence:** nothing goes wrong for a user or maintainer if it is ignored. This covers style, naming, preference, speculative cleanup and docs that are only imprecise. A missing test has a consequence only if the untested behavior would visibly break for users on a normal path.
- **Not confirmed:** neither a test nor the code clearly shows it. Keep security and data loss findings anyway, as a `question`.

## 5. Draft

Invoke `/pr-review-comments` with the findings kept by step 4. Give it each finding's `file:line`, claim, status, and for reproduced ones the test source and failure text. Reviewers' line numbers can be stale, so check them against the file first.

## Report

Finish with a table of every merged finding: kept or dropped, its validation status, and for each dropped finding the reason from step 4 with one line of explanation. Then list the drafted comments grouped by file.

## 6. Post (only when asked)

Skip this step unless the user asks to post. Then:

1. Ask the user how to post. A pending review is the default, because nothing is visible until the user submits it. Post immediately only if they ask. Also ask what to do with comments that have no file line, such as a PR description note. Offer to skip them or post them as a PR comment.
2. Run `gh pr view <n> --json headRefOid` and `git diff -U0 <base>...HEAD`.
3. Attach each comment to a line inside a diff hunk, because GitHub rejects inline comments on unchanged lines. If the right line is unchanged, move the comment to the nearest changed line that makes the same claim (for example the JSDoc that states it) and reword the body to name the original line.
4. Write each body to its own file in the scratchpad and build the payload with `jq --rawfile`, so the markdown needs no hand escaping. Leave out `event` and the top-level `body`, which keeps the review pending.
5. Create the review with `gh api repos/<owner>/<repo>/pulls/<n>/reviews --method POST --input <payload>` through a cheap subagent if available. Check that the state is `PENDING` and the comment count matches. On a 422, report the error and stop. Do not retry with other lines.
6. Never submit the review. Give the user the review link and tell them to submit it from the PR's "Files changed" tab.
