# Session summary

Project state between chats, read at the start of each mission. It keeps only the **state**, the **next mission**, the queue and the pending work, and the docs check fails when it passes 2,000 words. The rest goes where it is used:

- what a mission did, with its sources: the pull request body;
- a lasting decision: an [ADR](adr/README.md);
- a pitfall: the path-scoped rule, script, skill or document its task reads.

## Current state

| Item | State |
| --- | --- |
| Template | Core and `ts-playwright` pack released; the `python-behave-selenium` pack is paused ([ADR 0006](adr/0006-resume-copier-for-the-core-and-the-ts-pack.md)) |
| Latest release | [v2.2.1](https://github.com/brunoccalmeida/automation-template/releases/tag/v2.2.1) |
| Plugins | [`mission`](../plugins/mission/README.md) and [`supabase-audit`](../plugins/supabase-audit/README.md) |
| Open pull requests | None |
| Gate | `ci-passed`, which needs every job of [`ci.yml`](../.github/workflows/ci.yml) |

## Next mission

[#216](https://github.com/brunoccalmeida/automation-template/issues/216): the version hooks can prompt over SSH (P2, bug). It waits for nothing, but no local project uses an SSH address, so the pending work of the other projects, below, may be worth more.

## Queue

| Issue | Waits for |
| --- | --- |
| [#163](https://github.com/brunoccalmeida/automation-template/issues/163): the researcher suite's decision rule | A model change for the researcher |
| [#219](https://github.com/brunoccalmeida/automation-template/issues/219): review what #206 added (`blocked`) | 15 merged pull requests with the new record fields |
| [#234](https://github.com/brunoccalmeida/automation-template/issues/234): compare `scope-gap` findings after #230 (`blocked`) | 15 merged pull requests with the `Issue items` table |
| [#8](https://github.com/brunoccalmeida/automation-template/issues/8): the Python pack (`blocked`) | A second Behave/Selenium project |
| [#11](https://github.com/brunoccalmeida/automation-template/issues/11): adoption in the UAT (`blocked`) | #8 |

**Closed by decision.** Reopen only on a new fact; a plan change alone is not one.

| Issues | What was declined | Reason |
| --- | --- | --- |
| [#35](https://github.com/brunoccalmeida/automation-template/issues/35), [#40](https://github.com/brunoccalmeida/automation-template/issues/40) | Measure `ship-pr` and the reviewer on a cheaper model | In each issue |
| [#156](https://github.com/brunoccalmeida/automation-template/issues/156), [#157](https://github.com/brunoccalmeida/automation-template/issues/157), [#158](https://github.com/brunoccalmeida/automation-template/issues/158), [#159](https://github.com/brunoccalmeida/automation-template/issues/159), [#162](https://github.com/brunoccalmeida/automation-template/issues/162) | More reviewer measurements | In each issue |
| [#54](https://github.com/brunoccalmeida/automation-template/issues/54), [#56](https://github.com/brunoccalmeida/automation-template/issues/56) | Anthropic's native reviewers; a reviewer of our own on the pull request | [Plugin README](../plugins/mission/README.md#anthropics-native-reviewers) |
| [#26](https://github.com/brunoccalmeida/automation-template/issues/26), [#67](https://github.com/brunoccalmeida/automation-template/issues/67), [#114](https://github.com/brunoccalmeida/automation-template/issues/114) | Copilot; RTK; a hook for the conversation language | In each issue |
| [#112](https://github.com/brunoccalmeida/automation-template/issues/112) | Betterleaks v2 in `secret-scan` | [ADR 0026](adr/0026-keep-gitleaks-over-betterleaks-v2.md) |

## Pending work

**Next release.** A change to `template/` or `copier.yml` reaches the projects only from the next tag. Waiting for it:

- [#206](https://github.com/brunoccalmeida/automation-template/issues/206): the test scenarios section of `core.md`, the optional field of the Mission form and the comment of the pull request template.
- [#221](https://github.com/brunoccalmeida/automation-template/issues/221) and [#223](https://github.com/brunoccalmeida/automation-template/issues/223): `secret-scan` fails when it cannot read the history, and reads merge commits.
- [#227](https://github.com/brunoccalmeida/automation-template/issues/227): the source rule of `core.md` and a row of `AGENT_TOKEN_SPEND.md`.
- [#230](https://github.com/brunoccalmeida/automation-template/issues/230): the `Issue items` section of the pull request template.
- [#209](https://github.com/brunoccalmeida/automation-template/issues/209) and [#236](https://github.com/brunoccalmeida/automation-template/issues/236): `core.md` allows `/mission:ship-dependabot`, the command for every Dependabot pull request.
- [#238](https://github.com/brunoccalmeida/automation-template/issues/238): `core.md` says that a commit made after the review is reviewed too.
- [#245](https://github.com/brunoccalmeida/automation-template/issues/245): `core.md` asks for the tests to run on every system the project is developed on, and the `ts-playwright` pack asks which (`ci_systems`). `ci.yml` is rendered once, so an existing project changes its own.
- [#232](https://github.com/brunoccalmeida/automation-template/issues/232): the docs check fails on a session summary above 2,000 words, and the summary of a new project has no Pitfalls row. `copier update` never touches an existing summary.

Its notes tell the projects to run `copier update`, that the new `ci_systems` answer does not change an existing `ci.yml`, that a secret in an old merge commit can now turn their CI red, and that a session summary above 2,000 words does too, so it is reduced first.

**On the next Dependabot round,** check three things; a gap becomes an issue:

- `/mission:ship-dependabot` ships a real batch ([#209](https://github.com/brunoccalmeida/automation-template/issues/209)). It is the only path for these pull requests since [#236](https://github.com/brunoccalmeida/automation-template/issues/236), so follow its first run closely. Its script was run on real pull requests, its merges were not. On 2026-12-24, playwright-nextjs-e2e-ci (3), playwright-qa-starter-kit (2) and doc-intake-pipeline (1) had some open.
- An action used by both `core-checks.yml` copies gets one pull request that changes both ([ADR 0020](adr/0020-dependabot-bumps-the-template-workflow-copies.md), not yet seen working).
- `ship-dependabot` follows its rebase procedure as written ([#139](https://github.com/brunoccalmeida/automation-template/issues/139), [#145](https://github.com/brunoccalmeida/automation-template/issues/145), [#148](https://github.com/brunoccalmeida/automation-template/issues/148), [#202](https://github.com/brunoccalmeida/automation-template/issues/202)).

**In the other projects,** each in a chat of its own repository:

| Project | Pending |
| --- | --- |
| playwright-qa-starter-kit | `copier update` from v2.2.0 to v2.2.1. No conflict on a throwaway clone (2026-12-22), and the manual steps of the release notes are done |
| supabase-app-hardening | `copier update` from v1.0.1 straight to v2.2.1, never to a version in between, which would skip `docs/ai-workflow/README.md` ([#204](https://github.com/brunoccalmeida/automation-template/issues/204)). No conflict on a throwaway clone (2026-12-22). In its next session, check that the template update warning shows ([#195](https://github.com/brunoccalmeida/automation-template/issues/195)) |
| playwright-qa-starter-kit, supabase-app-hardening, playwright-nextjs-e2e-ci, uat-automation-framework, doc-intake-pipeline | Run the tests on every system the project is developed on ([#245](https://github.com/brunoccalmeida/automation-template/issues/245)), by the issue open in each: [145](https://github.com/brunoccalmeida/playwright-qa-starter-kit/issues/145), [202](https://github.com/brunoccalmeida/supabase-app-hardening/issues/202), [149](https://github.com/brunoccalmeida/playwright-nextjs-e2e-ci/issues/149), [217](https://github.com/brunoccalmeida/uat-automation-framework/issues/217), [107](https://github.com/brunoccalmeida/doc-intake-pipeline/issues/107) |
| playwright-nextjs-e2e-ci, uat-automation-framework | Copy [`core.md`](../.claude/rules/core.md) unchanged and reduce the project's rules to its own layer ([#45](https://github.com/brunoccalmeida/automation-template/issues/45)). Create the `reviewer-miss` label |
| doc-intake-pipeline, carreira | Create the `reviewer-miss` label ([#38](https://github.com/brunoccalmeida/automation-template/issues/38)) |
| supabase-app-hardening, playwright-qa-starter-kit, doc-intake-pipeline, uat-automation-framework | After updating the plugin, move the pitfalls out of the session summary, by the list in `close-mission` step 3 ([#232](https://github.com/brunoccalmeida/automation-template/issues/232)). In the first two, also bring the first paragraph in line with the [template's summary](../template/docs/PROJECT_SESSION_SUMMARY.md.jinja). On 2026-12-24 the summaries had 6,599, 3,398, 3,145 and 2,400 words. Start with supabase-app-hardening, the largest. The first two do it before they update to the next release, whose docs check fails above 2,000 words; doc-intake-pipeline, not generated from the template, gets a check of its own; uat-automation-framework is within its own limit (16,000 characters) and only has pitfalls to move |

The plugin was updated to `38b49ec` in all seven projects that use it (these six and this repository) on 2026-12-23, with `claude plugin marketplace update brunoccalmeida-plugins`, then `claude plugin update mission@brunoccalmeida-plugins --scope project` in each project root. The new `close-mission` step 3 ([#232](https://github.com/brunoccalmeida/automation-template/issues/232)) needs the same update again. This repository and doc-intake-pipeline got it on 2026-12-27, on the Mac; in the other five, the old step sends pitfalls to the summary until they are updated. Until a project gets the fix of [#247](https://github.com/brunoccalmeida/automation-template/issues/247), its outdated-plugin warning also appears after merges that left the plugin alone.
