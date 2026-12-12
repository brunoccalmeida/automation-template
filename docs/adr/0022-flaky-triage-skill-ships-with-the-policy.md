# 22. The flaky-triage skill ships in the template, next to the policy it applies

- **Status:** Accepted
- **Date:** 2026-12-12

## Context

`docs/FLAKY_TESTS.md` is template-owned ([ADR 0008](0008-core-rules-and-documents-in-the-generated-project.md)), and no always-loaded rule points to it. In playwright-qa-starter-kit, the evidence of a flake (kit#54) was lost: a `tail` filter cut the error, and the re-run replaced the runner's output folder before anyone saved it. #116 asked whether the procedure belongs in a skill, a gate, or neither.

Facts from the Claude Code docs, read 2026-12-12:

- **A multi-step procedure belongs in a skill.** "Create a skill when you keep pasting the same instructions, checklist, or multi-step procedure into chat, or when a section of CLAUDE.md has grown into a procedure rather than a fact" ([Skills, "When to use a skill vs. CLAUDE.md"](https://code.claude.com/docs/en/skills.md)). Only the description stays in context, and Claude "can load it automatically when relevant to your conversation" (same page, "Control who invokes a skill").
- **A hook gate is possible.** Every hook input carries `session_id`, `transcript_path` and `cwd` ("Common input fields"); `PostToolUseFailure` fires when a Bash command exits non-zero, with an `error` that starts `Exit code N`; and a `PreToolUse` hook's `"deny"` "prevents the tool call" ("PreToolUse decision control") ([Hooks](https://code.claude.com/docs/en/hooks.md)). So one hook could record a failed test command in a per-session file, and another could deny the next run of that command.
- **Eval runs load no project skill.** They load only the plugin under test; "no `.claude/` directory ... loads ... even one a `scaffold_script` wrote." Bash is granted only in a sandbox, and native Windows has none ([Plugin evals, "How runs are isolated"](https://code.claude.com/docs/en/plugin-evals.md#how-runs-are-isolated)).

## Decision

1. **A model-invoked skill, `template/.claude/skills/flaky-triage/SKILL.md`, template-owned.** It ships in the same `copier update` as the policy it applies. It puts the steps in order and points to the policy's sections instead of restating them. The step a re-run destroys comes first: save the full output and the runner's evidence. The other steps follow: decide whose defect it is, open the issue before re-running, re-run on the same commit, find the root cause. Judgment: a skill in the `mission` plugin would reach projects that have no `docs/FLAKY_TESTS.md`, and its version would drift from the template's policy. ADR 0019 also keeps `mission` to the mission cycle.
2. **No gate.** Judgment, for three reasons:
   - **It cannot check the step that matters.** What must happen before the re-run is that the evidence is saved somewhere the run does not clean, and nothing marks that mechanically. The hook could only block the re-run. That block would also stop the re-runs the policy allows: "to confirm the flake, and to unblock unrelated work once the issue exists" (`FLAKY_TESTS.md`, section 1).
   - **Recognising the test command is brittle.** It would mean matching the `test` contract, while agents also run one file or one test through the runner directly; every session in the measurement below did. The hook would miss those runs or block unrelated commands.
   - **The skill already reached the step.** It did so in 3 of 3 sessions.
3. **The trigger suite runs on an eval-only plugin, `evals/flaky-triage/`.** It wraps a copy of the skill, and `tests/test_template.py` requires that copy to be byte-identical to the shipped one, as it already does for `core.md`. The marketplace does not list this plugin.

## Consequences

- **What it was measured on** ([evals README](../../evals/flaky-triage/README.md)):
  - **Triggering:** the description loaded the skill in 30 of 30 should-trigger runs and stayed out of 30 of 30 near misses.
  - **Behaviour, in a generated project with a real flake:** with the skill, 3 of 3 sessions saved the runner's evidence and wrote the issue before re-running. Without it, 0 of 3 did; they wrote the issue only at the end. All six reported the flake in their final answer.
  - **Limits:** 3 runs per arm, `opus` only.
- **No always-loaded line moves.** No rule mentioned the policy before or after: always-loaded lines stay 164 in a project generated with the `ts-playwright` pack (`CLAUDE.md` 30, `core.md` 134), because this change edits neither file. The skill listing grows by one description (430 characters), sent in every request of a session.
- **Revisit when** a flake's evidence is lost again in a project that has the skill: that is the case for a gate despite its cost.
