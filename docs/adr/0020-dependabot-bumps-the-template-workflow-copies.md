# 20. Dependabot bumps the template's `.yml` workflow copies with the root ones

- **Status:** Accepted; partly supersedes [ADR 0016](0016-dependabot-for-the-pinned-ci-tools.md), decision 4
- **Date:** 2026-12-10

## Context

[ADR 0016](0016-dependabot-for-the-pinned-ci-tools.md), decision 4, left the template's action pins to be bumped by hand, because no support was documented for a workflow outside `/.github/workflows`. `template/.github/workflows/core-checks.yml` is a `.yml` copy of the root `core-checks.yml`, and `tests/test_template.py` fails when the two differ. So every Dependabot bump of an action they share failed CI until a human commit synced the copy (#147, CI run 48669740843; #149). Meanwhile `ci.yml.jinja` drifted: `actions/setup-node` v7.1.0 in the template, v7.2.0 at the root.

Facts that shaped the decision (read 2026-12-10):

- **Which files are read.** For `github-actions`, only the directory `/` reads `action.yml`/`action.yaml` and `.github/workflows`; any other configured directory is read as is (`workflows_dir = "."`), its files filtered by `MANIFEST_FILE_PATTERN = /\.ya?ml$/` ([dependabot-core](https://github.com/dependabot/dependabot-core) commit `51cb2e3`, `github_actions/lib/dependabot/github_actions/file_fetcher.rb`, `workflow_files`, and `constants.rb`). So the template's workflows are reached through `/template/.github/workflows`, not `/template`, and a `.jinja` file is never read. The documentation describes only `/` for this ecosystem ([Dependabot options reference](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference)).
- **Grouping across directories.** `directories` lists several directories. Under `groups`, `group-by: dependency-name` makes Dependabot "create a single pull request for each dependency update across all specified directories, rather than separate pull requests per directory", and "Applies to **version updates only**" (options reference, `group-by`). Before it, Dependabot "generated a separate pull request for each directory where a dependency needed updating" ([changelog, 2026-02-24](https://blog.github.com/changelog/2026-02-24-dependabot-can-group-updates-by-dependency-name-across-multiple-directories/)). No example in the documentation combines `group-by` with `patterns`.

## Decision

1. **The `github-actions` entry lists `/` and `/template/.github/workflows`**, and its group sets `group-by: dependency-name`, so one pull request bumps an action in both copies. `tests/test_ci_tools.py` fails when a `.github/workflows` holding YAML is not listed or the group has no `group-by`.
2. **The `.jinja` workflows stay manual**, as in ADR 0016: their pins are synced with the root's in the change that notices the drift. No parity test for them, since it would fail every Dependabot bump of an action they share until a human sync, the failure this record removes.

## Alternatives

- **Document the hand sync and keep `directory: "/"`:** what #147 did, once per shared bump.
- **`directories` without `group-by`:** one pull request per directory, each changing one copy and failing the parity test (inferred from the changelog above; no page states it for a group).
- **One grouped pull request for all actions:** the options reference and the grouping tutorial ([Optimizing pull request creation](https://docs.github.com/en/code-security/tutorials/secure-your-dependencies/optimizing-pr-creation-version-updates)) show no setting that groups every dependency across directories into one pull request; `group-by` trades it for one pull request per action.

## Consequences

- Several pull requests per weekly round instead of one, one per action that has an update.
- A security update of an action still comes per directory and fails the parity test until the other copy is synced by hand.
- Dependabot reads `dependabot.yml` from the default branch only, so the setting is first proved by the first Dependabot run after the merge: a pull request per action changing both `core-checks.yml` copies, and a "Dependabot Updates" run with no error. Until then it rests on the source reading above.
