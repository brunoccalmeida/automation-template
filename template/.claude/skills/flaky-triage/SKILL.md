---
name: flaky-triage
description: Triage a test that failed, before running it again. Use when a test run fails, including in the middle of other work, when a test failed and then passed on a re-run, when a test fails only sometimes, or when a CI run went red and then green on the same commit. Saves the failure's full evidence first, then applies the project's flaky test policy, docs/FLAKY_TESTS.md. Not for writing new tests or explaining what a flaky test is.
---

# Flaky test triage

The rules are in [`docs/FLAKY_TESTS.md`](../../../docs/FLAKY_TESTS.md); this skill puts its steps in order. The first step is the one that is lost for good when skipped: a re-run overwrites what the failure left, and the next run may pass.

## 1. Save the evidence before any re-run

- Send the failed run's complete output to a file, with no `tail`, `head` or `grep` between the runner and the file; filter the file afterwards. The error of every failed attempt is needed, not only its last line.
- Copy the evidence the failure left (screenshots, traces, logs: the stack documents where) to a folder the next run does not clean.
- Write down the commit SHA, and in CI the run URL.

## 2. Decide whose defect it is

`git diff --name-only <main-branch>...HEAD` (the `main-branch` contract in `CLAUDE.md`):

- **The branch adds or changes the test:** the flake is a defect of this change. Fix it here; it does not merge flaky.
- **Any other test:** open an issue titled `test: flaky <what failed>` **before** re-running, with what the policy's section 1 lists: test ID, every error in full, SHA, run URL, rate, the saved evidence, hypotheses labelled as hypotheses.

## 3. Confirm on the same commit

Re-run only now, on the same commit, keeping each run's full output. A pass confirms the flake; the same failure again means a real failure, not a flake. A manual re-run never makes a failure go away unrecorded.

## 4. Find the root cause

Follow the policy's sections 2 and 4: rule out, reproduce and inject before guessing; close only on an observed cause, pinned by a test seen failing. A retry never passes a build (section 3), and quarantine is the last resort, with limits (section 5).
