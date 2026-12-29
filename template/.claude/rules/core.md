# Core rules

This file comes from the project template and is identical in every project. Do not edit
it here. Project-specific rules go in the project's `CLAUDE.md`; an exception to a rule
below goes there too, naming the rule and the reason.

## Contracts

Commands differ between projects, so these rules and the `mission` plugin refer to each
one by a fixed role name. The project's `CLAUDE.md` has a contracts table mapping each
role to its real value: a command, a branch, a check or a path.

| Role | Meaning |
| --- | --- |
| `check` | Static checks: lint, types, formatting |
| `test` | The test suite |
| `smoke` | The fastest end-to-end proof that the project runs |
| `main-branch` | The branch pull requests merge into |
| `gate` | The single CI check the branch ruleset requires |
| `session-summary` | The file with the project state and the next mission |

## Test scenarios before the first test

A test seen failing proves what it asserts, not that the right case was thought of. So,
before the first test of a change in behavior, list in the issue or the pull request the
scenarios that apply, from three groups:

- unusual input;
- timing, concurrency or earlier state;
- environment or external failure.

List only the ones that apply; when none does, one line says why. A text-only change
needs no list. Test each with the smallest case that shows the cause, on the version the
project runs on. Only when the code is published to run on versions the project does not
choose, also cover the oldest and the newest supported ones.

## Every test was seen failing

A test that never failed proves nothing.

1. **Test first:** write the test, run it, and see it fail for the expected reason;
   implement the minimum to pass; refactor while green.
2. **Mutation:** if a test passes from the start, break what it protects on purpose, see it
   fail with a message that points at the problem, and undo.

Record in the commit how the failure was seen (command and error). Gates (lint, CI) follow
the same rule: prove with a probe that they reject what they should.

## Tests run on every system the project is developed on

A test that depends on one operating system passes in CI and fails on someone's machine.
So CI runs the tests on each system the project is developed on, and the `gate` needs all
of them. A test that cannot run on one of them says why where it is skipped; when the
whole suite cannot, or a system is left out for its cost, the reason goes in the project's
`CLAUDE.md`.

## Never change a test just to make it pass

A failing test means the code is wrong until shown otherwise; fix the code. Change a test
only when it contradicts the requirement, and say so in the commit. Never weaken an
assertion, copy the actual value into the expected one, skip or delete a test, raise a
timeout or add a retry to hide a failure, or special-case the code for test inputs. If a
test looks wrong or the task looks infeasible, stop and say so instead of working around it.

## Best practices

- Source before proposing: back every claim about how an external tool, library or standard
  works, or about current practice, with a source, official documentation for the version
  in use first. If none is in the repository or the conversation, find one first and read
  the source's own text, not a fetch tool's summary; a long read, or a source whose text
  you cannot get, goes to `mission:researcher`. A proposal with no such claim needs no
  research. Separate sourced facts from your own judgment.
- When there is more than one way, recommend the established practice and name the
  principle behind it (YAGNI, fail fast, DRY...).
- Custom investigation or measurement only when the expected saving clearly exceeds its
  cost; label estimates and assumptions as such.
- No shortcuts for convenience; a deviation needs an explicit reason in the commit, the
  docs, or an ADR.
- A rule that contradicts current best practice is replaced, not worked around.

## Mission cycle (one mission per chat)

Each chat handles one mission (one issue); state lives in the repository, not in the
conversation. Handoff never waits for the user to ask; only the merge does.

- **Start:** read the `session-summary`; list open issues and pull requests; propose the
  highest-priority mission (blocker → security → visibility → tech debt) and confirm.
- **Close:** run `/mission:close-mission`; the mission record goes in the pull request body.

## Context and tokens

- Always-loaded rules stay under 200 lines per file and hold only what cannot be inferred
  from the repository. Rules for one part of the code go in path-scoped files; procedures
  for one kind of task go in skills.
- Write rules concrete enough to verify, in plain words, without IMPORTANT or MUST. A rule
  with no exceptions becomes a test, hook or deny rule.
- Filter output at the source (`grep`, `head`, `--jq`, failed-job logs only). Prefer a CLI
  over an MCP server when both exist.
- Read web documentation by section: in full, the sections that answer the question and
  the ones they refer to for it, without loading the rest of the page. A long read goes to
  `mission:researcher`.
- A pipe returns the last command's exit status and `;` runs the next command after a
  failure, so both let a failed step pass as done (`masked-exit-code`). When a later step
  depends on a command succeeding, chain it with `&&` (in a shell without `&&`, such as
  Windows PowerShell, after a native command: `; if ($LASTEXITCODE -eq 0) { ... }`) and
  do not pipe it into a filter: send its output to a file, check its status, then filter
  the file.
- Use a subagent only for parallel independent work, verbose output (wide searches,
  documentation, logs), or an independent review; it does not give a better answer.
  Decisions and diagnosis stay in the main session.
- Keep the model fixed during a chat. Effort may go up for a hard step (a bug in
  unfamiliar code, a flaky test) and come back after it, unless the change would discard
  the prompt cache.

## Wait for the result before acting

Every read or decision after an action waits for the action's result, never an
intermediate state. Ask: "does this see the result, or a state that is still changing?"

- CI checks: right after a push, green checks still belong to the previous commit; query
  by the current head SHA. A missing check is pending.
- "Not known yet" is not "yes": pending, `UNKNOWN` or an empty answer mean wait.
- Wait on a condition, never on a fixed time; when polling, the interval only sets the
  pace, the condition ends the loop.
- When the final state can equal the initial one, change the initial state before acting
  (for example, clear the old error before sending again); otherwise a read that sees the
  old state passes as if the action worked.

## Diagnosing errors

Never guess a fix: observe (full message, log), put it in context, look for the same
pattern elsewhere, find the root cause, fix every affected place, and validate with no
regression. Report the observed error, root cause, analysis, proposed fix with its
reason, and prevention.

## Git and pull requests

- Conventional Commits; atomic commits.
- One open pull request at a time; finished work waits in a local commit. Why: the ruleset
  requires an up-to-date branch, so each merge makes every other open pull request update
  its branch and run CI again.
- Before opening the pull request, `mission:reviewer` reviews the diff against the issue and
  `REVIEW.md`; fix valid findings and record dismissed ones with the reason. A commit made
  after that review (a fix of a finding or of a failed check, a conflict resolved by hand)
  is reviewed too, before it is pushed. A merge of the `main-branch` with no conflict is not.
- Only the user merges, with `/mission:ship-pr` or, for Dependabot's pull requests,
  `/mission:ship-dependabot`; never `--admin`.
- Never commit credentials; `.env` stays out of Git.

## Engineering defaults

- Do only what the task asks: no features, refactors or "improvements" beyond it, no
  helpers or abstractions for one-time use, no configurability nobody asked for, and no
  comments or docstrings on code you didn't change (comment only logic that isn't
  self-evident). Why: every extra line must be reviewed and maintained, and an unrequested
  change hides inside the requested one in the diff.
- Handle errors only where they can occur: at system boundaries (user input, external
  APIs, files, network). There, fail with a message that names the cause; never swallow
  an error with an empty catch or a fallback that hides it. Why: a hidden failure
  surfaces later, far from its cause, while the tests stay green.
- Code (identifiers, comments, test names) and commit messages are in English; documentation
  is in the language set by `Documentation language:` in the project's `CLAUDE.md`, English
  when it sets none. Why: English is the one language nearly all programmers can read, so
  the code stays open to whoever maintains it next; documentation is read by the project's
  audience, who may read another language.
