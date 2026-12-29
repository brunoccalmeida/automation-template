# Architecture Decision Records

Each file records one decision that is expensive to reverse: the context, the decision and its consequences, in the format proposed by Michael Nygard ([Documenting Architecture Decisions](https://cognitect.com/blog/2011/11/15/documenting-architecture-decisions)).

An accepted record is never rewritten. A decision that changes gets a new record that supersedes the old one, so the history of *why* survives.

| ADR | Decision | Status |
| --- | --- | --- |
| [0001](0001-use-copier.md) | Distribute the template with Copier | Accepted; partly superseded by 0004 |
| [0002](0002-core-plus-packs-split-by-tool.md) | One repository: a shared core plus packs split by tool | Accepted |
| [0003](0003-stack-agnostic-core-defines-contracts.md) | The core is stack-agnostic and defines contracts that packs implement | Accepted; partly superseded by 0004 |
| [0004](0004-partial-resumption-with-a-plugin.md) | Partial resumption: distribute the shared harness as a Claude Code plugin | Accepted; partly superseded by 0006, 0024 |
| [0005](0005-keep-seen-failing-as-the-core-testing-principle.md) | Keep "every test was seen failing" as the core's only testing principle | Accepted; partly superseded by 0025 |
| [0006](0006-resume-copier-for-the-core-and-the-ts-pack.md) | Resume Copier for the core and the `ts-playwright` pack | Accepted |
| [0007](0007-test-the-template-by-generating-the-core.md) | Test the template by generating the core, with a hash-locked Copier | Accepted; partly superseded by 0017 |
| [0008](0008-core-rules-and-documents-in-the-generated-project.md) | Core rules and documents in the generated project: ownership, line endings and retries | Accepted |
| [0009](0009-contracts-as-copier-answers-and-a-shared-harness.md) | Contracts as Copier answers, the marketplace in the core, and this repository on its own core | Accepted; partly superseded by 0012, 0019, 0023 |
| [0010](0010-claude-code-enforcement-in-the-core.md) | Claude Code enforcement in the core: deny rules and a SessionStart hook | Accepted |
| [0011](0011-ci-enforcement-as-a-reusable-core-workflow.md) | CI enforcement in the core: a reusable workflow with encoding, secret scan and workflow audit | Accepted |
| [0012](0012-github-files-rendered-by-the-core.md) | GitHub files rendered by the core: the CI caller, the ruleset, Dependabot and the mission templates | Accepted |
| [0013](0013-new-project-applies-the-github-settings-with-a-shared-script.md) | `/new-project` applies the GitHub settings with a shared script | Accepted |
| [0014](0014-ts-playwright-pack-walking-skeleton.md) | The `ts-playwright` pack as a walking skeleton chosen by an answer | Accepted |
| [0015](0015-ts-playwright-pack-hardening.md) | Hardening of the `ts-playwright` pack: OSV audit, ignore sentinel, compact agent output, report as an artifact | Accepted |
| [0016](0016-dependabot-for-the-pinned-ci-tools.md) | Dependabot for the pinned CI tools: `uv` for Copier, `npm` for the CLI with a test on `allowScripts`, the `.jinja` pins stay manual | Accepted; partly superseded by 0017, 0020 |
| [0017](0017-pinned-ci-tools-outside-dot-github.md) | The pinned CI tools live outside `.github/`, where Dependabot cannot open pull requests for them | Accepted |
| [0018](0018-business-rules-document-in-the-generated-project.md) | A business rules document in the generated project, named by path in `CLAUDE.md`; no new reviewer checks without a measured gap | Accepted |
| [0019](0019-domain-skills-in-a-plugin-of-their-own.md) | A domain skill ships in a plugin of its own, which the template does not enable: `supabase-audit` | Accepted; partly superseded by 0023 |
| [0020](0020-dependabot-bumps-the-template-workflow-copies.md) | Dependabot bumps the template's `.yml` workflow copies with the root ones (`directories`, `group-by: dependency-name`); the `.jinja` pins stay manual | Accepted |
| [0021](0021-no-skill-in-the-reviewer.md) | The reviewer loads no skill; its knowledge comes from `CLAUDE.md`, `REVIEW.md` and `docs/BUSINESS.md`, until a measured gap needs one | Accepted |
| [0022](0022-flaky-triage-skill-ships-with-the-policy.md) | The `flaky-triage` skill ships in the template, next to the flaky policy it applies; no gate, and its trigger suite runs on an eval-only plugin | Accepted |
| [0023](0023-ts-playwright-pack-enables-the-typescript-language-server-plugin.md) | The `ts-playwright` pack enables the `typescript-lsp` plugin in the generated `.claude/settings.json`; the core render stays the same | Accepted |
| [0024](0024-template-update-warning-in-the-plugin.md) | The warning that a project is behind its template lives in the `mission` plugin and reads the tags with `git ls-remote`; the plugin carries the hooks of the mission cycle | Accepted |
| [0025](0025-test-scenarios-before-the-first-test.md) | Test scenarios are listed before the first test, and an escaped `logic-gap` or `red-not-seen` records the missed condition and the stage | Accepted |
| [0026](0026-keep-gitleaks-over-betterleaks-v2.md) | The secret scan stays on gitleaks; Betterleaks v2 raises too many false alarms on test projects, with the facts that reopen the evaluation | Accepted |
| [0027](0027-secret-scan-fails-when-the-history-is-not-read.md) | The secret scan fails when gitleaks could not read the whole history, by two lines of its log, tested with the pinned release | Accepted; gap on merge commits closed by 0028 |
| [0028](0028-secret-scan-reads-merge-commits.md) | The secret scan reads merge commits: git's `remerge` format, and a second scan with `first-parent` for merges of three or more parents | Accepted |
| [0029](0029-one-approval-ships-a-dependabot-batch.md) | One approval of a table ships a batch of Dependabot pull requests; a script decides what that approval does not cover | Accepted; partly superseded by 0030 |
| [0030](0030-ship-pr-does-not-ship-dependabot-pull-requests.md) | `ship-pr` stops on a Dependabot pull request, since its auto-merge can merge versions nobody approved; `ship-dependabot` ships them, a single one included | Accepted |
| [0031](0031-tests-run-on-every-system-the-project-is-developed-on.md) | CI runs the tests on every system the project is developed on; the `ts-playwright` pack asks which, with Linux alone as the default | Accepted |
