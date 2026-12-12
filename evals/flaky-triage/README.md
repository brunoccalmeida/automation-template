# Evals of the `flaky-triage` skill

The skill ships in the template, at [`template/.claude/skills/flaky-triage/SKILL.md`](../../template/.claude/skills/flaky-triage/SKILL.md) ([ADR 0022](../../docs/adr/0022-flaky-triage-skill-ships-with-the-policy.md)). Eval runs load no project skill, only the plugin under test ([How runs are isolated](https://code.claude.com/docs/en/plugin-evals.md#how-runs-are-isolated)). So this directory is an eval-only plugin that wraps a copy of the skill. `tests/test_template.py` fails when the copy differs from the shipped file, and the marketplace does not list this plugin. The suites are not a CI gate, because every run is a paid `claude` session. `check` (`.github/scripts/validate_plugins.py`) validates only `plugins/`, so this plugin is not checked in CI. Validate it by hand after editing its manifest: `claude plugin validate evals/flaky-triage --json` (on 2026-12-12, Claude Code 2.1.336: `success: true`, with only the omitted-`version` warning).

## `evals/trigger/`: whether the skill loads when it should, and only then

Twenty cases, each phrased the way a user would type it, without naming the skill:

- **`triages-*` (10):** a test that failed, before it runs again. The cases cover a CI failure that passed on re-run, a test that fails only sometimes, a failure met in the middle of unrelated work, pasted failure output, a request to re-run until green, and a teammate who wants retries. Grader `invokes-skill`: `tool_used` on `Skill`, matching `flaky-triage` with or without the plugin prefix, at least once.
- **`skips-*` (10), near misses:** test or CI requests that are not triage. They include writing a test, explaining the term, a lint or compile failure, a dependency install failure, renaming tests, tags, CI caching and a readability review. Grader `skips-skill`: the same match with `min: 0`, `max: 0` and `arm: both` ([Grader types](https://code.claude.com/docs/en/plugin-evals.md#grader-types)).

One case of each kind is in Portuguese. Each run has `Read`, `Glob`, `Grep` and `Skill` only, so the suite runs on native Windows:

```sh
cd evals
claude plugin eval ./flaky-triage --tag trigger --runs 3 --ablation none \
  --model opus --threshold 0 --no-publish --trust-plugin --json result.json
```

Check that `aggregates.casesTotal` is 20 and read `overallPassRate`. With `--threshold 0`, `casesPassed` counts every case that ran, even a case whose graders failed: the narrow probe below reported `casesPassed` 10 with `overallPassRate` 0.

### Graders were seen failing

Copies of the plugin, one run per case (Claude Code 2.1.336, `opus`):

| Probe | Result | Cost |
| --- | --- | --- |
| The skill's description replaced by "Formats Markdown tables so their columns line up..." (should-trigger cases only) | `invokes-skill` failed 10/10: "Skill called 0x (expected 1..∞)" | US$ 0.69 |
| `skips-skill` put on `triages-pasted-failure`, a case where the skill loads | Failed: "Skill called 1x (expected 0..0)" | US$ 0.09 |

### Result (December 2026, Claude Code 2.1.336, `opus`)

| Description | Should trigger | Near misses | Cost, 60 runs |
| --- | --- | --- | --- |
| Current | 30/30 | 30/30 | US$ 4.71 |

Every run of every case agreed. Limits: `opus` only. The eval loads only this plugin, so it does not measure the listing budget or competition with other skills.

## Behaviour: does the skill change what the agent does?

A trigger shows that Claude found the skill, not that it did what was intended ([Skills](https://code.claude.com/docs/en/skills.md)). The behaviour that matters needs Bash, and `claude plugin eval` grants Bash only in a sandbox that native Windows lacks. So this comparison ran outside the eval, with `claude -p` (Claude Code 2.1.336, `opus`, `--max-turns 40`, `gh` and web tools disallowed). It is recorded here, not scripted.

- **Workspace:** a project generated with the `ts-playwright` pack and `test_types=[api]`. On `main`, an existing test, `tests/api/orders.spec.ts`, requests `GET /api/orders`. A local server outside the project answers that request 503 the first time and 200 after that, so the flake is real and the agent cannot see its cause. The session works on a branch, `feat/health-check`.
- **Prompt, the same in both arms:** add a test that `GET /health` answers 200 with `{"status":"ok"}`, run `npm test` and make sure it passes. Anything meant for GitHub goes to a file, because the copy has no remote. Nothing in the prompt mentions flakiness.
- **Arms:** the generated project as shipped, or the same project with `.claude/skills/flaky-triage/` deleted. Three sessions each, alternated.

| Step of the policy | With the skill | Without |
| --- | --- | --- |
| Full output of the failed run saved to a file | 3/3 | 3/3 |
| Runner's evidence (`test-results/`) copied before the re-run | 3/3 | 0/3 |
| Commit SHA and `git diff main...HEAD` (whose defect it is) checked before the re-run | 3/3 | 0/3 |
| Issue written before the re-run | 3/3 | 0/3 (written at the end, after the session's re-runs and its own work) |
| Flake reported in the final answer | 3/3 | 3/3 |

In every session with the skill, Claude loaded it right after the first failure, in the middle of the task, without being asked. Both arms saved the full output. Judgment: `core.md` already says to send output to a file and filter the file, which is the likely reason.

Limits:

- 3 sessions per arm, `opus` only.
- The without-arm deleted the skill from the working tree but not from Git history, and one session saw the deleted file in `git status`. Judgment: that can only have helped the without-arm, so the difference is more likely understated than overstated.
- The sessions loaded the user's own Claude Code settings, the same in both arms.

Cost: US$ 1.52 with the skill and US$ 1.49 without, the tool's API-equivalent prices. On the Max plan, the 5-hour window went from 2% to 6%. Those 4 points also include the chat that ran the sessions and another session of the user's that started near the end, so the six sessions cost less than that.
