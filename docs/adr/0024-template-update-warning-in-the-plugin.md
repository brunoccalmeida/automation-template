# 24. The warning that a project is behind its template lives in the plugin

- **Status:** Accepted
- **Date:** 2026-12-21
- **Supersedes in part:** [ADR 0004](0004-partial-resumption-with-a-plugin.md), item 6 (what goes in the plugin and what stays in each project)

## Context

A generated project records the template release it came from in `.copier-answers.yml`, and nothing told anyone that a newer one existed (#195). On 2026-12-21, the two generated projects, playwright-qa-starter-kit and supabase-app-hardening, were on v1.0.1 with v2.2.0 published. Both have the `mission` plugin enabled.

ADR 0004, item 6, limits the plugin to `close-mission`, `ship-pr` and `reviewer`, and keeps hooks in each project. The plugin has carried hooks since #31 and the `researcher` agent since #34, and no ADR recorded the change (#198).

Facts, read 2026-12-21:

- **What Copier records.** `_commit` is the output of `git describe --tags --always` on the template, and `_src_path` is the source as typed, so `gh:owner/repo` stays a shortcut ([Copier 9.19.1, `_template.py`](https://github.com/copier-org/copier/blob/v9.19.1/copier/_template.py)). On a tag, `git describe` gives the tag alone; after one, `<tag>-<count>-g<hash>` ([git-describe](https://git-scm.com/docs/git-describe)).
- **What `copier update` moves to.** It compares "all available Git tags" by PEP 440 and takes the latest ([Updating a project](https://copier.readthedocs.io/en/stable/updating/)). The tags come from `git ls-remote --tags --refs`, and pre-releases are left out by default ([Copier 9.19.1, `_vcs.py`](https://github.com/copier-org/copier/blob/v9.19.1/copier/_vcs.py)).
- **Copier has its own check,** `copier check-update` ([Checking for updates](https://copier.readthedocs.io/en/stable/updating/#checking-for-updates)). It clones or refreshes the template to answer.
- **The first prompt waits for the hook:** "Claude Code sends your prompt once the synchronous SessionStart hooks finish". Matching hooks run in parallel, and Claude receives every `additionalContext` ([Hooks reference](https://code.claude.com/docs/en/hooks.md)).

Measured on Windows, one run each: `copier check-update` took 7.1 s with an empty cache and 6.4 s with a warm one; `git ls-remote` took 0.5 s.

## Decision

1. **The warning is a `SessionStart` hook of the `mission` plugin,** [`check-template-version.sh`](../../plugins/mission/scripts/check-template-version.sh), on `startup` and `clear`. A warning that an update is due must not depend on that update: in the template, it would reach a project only after the `copier update` it asks for. The plugin has its own update path and its own outdated warning.
2. **It reads the tags with `git ls-remote`** and compares `_commit` with the highest `vX.Y.Z` tag. It prints the warning, for the user and for Claude, only when the project is behind.
3. **Only plain `vX.Y.Z` tags count** (*judgment call*; it is the form this template releases). A `_commit` in any other form names no release, so the hook says so on stderr and does not compare.
4. **What the plugin carries, replacing item 6 of ADR 0004:** the skills and agents of the mission cycle, and the hooks that guard them or report that something the mission start relies on is outdated. **What stays in each project:** `permissions.deny`, stack documentation skills, `CLAUDE.md`, and the hooks of the core, such as the one in [ADR 0010](0010-claude-code-enforcement-in-the-core.md).

## Alternatives

- **In the template's `session-start.sh`,** as #195 suggested. It would also cover a generated project without the plugin, but it would miss every project that is behind today. ADR 0010 chose the template for the mission start lists because the mission cycle is a core rule and a project without the plugin gets them too. That second reason counts against this decision, and it weighs less here (*judgment call*): the lists work in whatever version the project has, while this warning would be missing exactly where it is needed.
- **`copier check-update`.** No version comparison of our own, but the first prompt would wait 6 to 7 s at every start and `/clear`, and Copier would have to be on the `PATH` of every machine that opens the project.
- **A scheduled workflow or a bot in each project.** It would have to be rendered by the template, with the same dependency as the first alternative.

## Consequences

- The warning reaches a project with the next plugin update, with no template release.
- A generated project that does not have the plugin installed gets no warning. The template enables the plugin in `.claude/settings.json`, so this is the project of someone who has not installed it yet.
- The plugin now reads a Copier file. In a project without `.copier-answers.yml` the hook prints nothing, and in a project of another Copier template with `vX.Y.Z` tags the warning is just as true.
- Of the forms of `_src_path` Copier accepts, the hook translates only `gh:`, the one this template's README installs with; any other goes to `git` as written. `gl:` and `git+https://` are not Git URLs, so a project generated from one gets no warning, only the reason on stderr. They come in when a project uses them (YAGNI).
- Every session start and `/clear` runs a second `git ls-remote`, in parallel with the plugin's own version check, with the same 10-second limit.
- Not established: whether the interface shows both messages when the plugin and the template are outdated at once. The reference guarantees only that Claude receives both contexts.
