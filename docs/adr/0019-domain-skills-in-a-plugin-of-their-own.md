# 19. A domain skill ships in a plugin of its own, which the template does not enable

- **Status:** Accepted; partly superseded by [ADR 0023](0023-ts-playwright-pack-enables-the-typescript-language-server-plugin.md) (the generated file enables `mission` only in the core render; the `ts-playwright` pack adds `typescript-lsp`)
- **Date:** 2026-11-29

## Context

supabase-app-hardening evaluated a skill for writing up and rating the findings of a Supabase configuration review and kept it ([supabase-app-hardening#35](https://github.com/brunoccalmeida/supabase-app-hardening/issues/35), record in [supabase-app-hardening#70](https://github.com/brunoccalmeida/supabase-app-hardening/pull/70)). It lived only in `~/.claude/skills/` on one machine, with no version control (#119). The documented way to share a skill across repositories is a plugin ([Skills](https://code.claude.com/docs/en/skills.md), "Share skills"). This marketplace had one plugin, `mission`, which every generated project enables and which names no stack ([ADR 0003](0003-stack-agnostic-core-defines-contracts.md)). [ADR 0009](0009-contracts-as-copier-answers-and-a-shared-harness.md), decision 3, had the template's settings test enable every plugin of the marketplace, "so ... a new plugin breaks it"; this record replaces that part.

Facts that shaped the decision (read 2026-11-29):

- "In a regular session, skill descriptions are loaded into context so Claude knows what's available, but full skill content only loads when invoked." `claude plugin details` reports "the number of tokens the plugin adds to every session where it's enabled" ([Skills](https://code.claude.com/docs/en/skills.md); [Discover plugins](https://code.claude.com/docs/en/discover-plugins.md), "See what an installed plugin adds to your sessions").
- "The budget scales at 1% of the model's context window." "When the listing overflows, Claude Code drops descriptions starting with the skills you invoke least" ([Skills, skill descriptions are cut short](https://code.claude.com/docs/en/skills.md#skill-descriptions-are-cut-short)).
- A plugin can be enabled at user scope, "in every project on this machine", or at project scope, "for everyone who works in this repository", from the committed `.claude/settings.json` ([Choose an install scope](https://code.claude.com/docs/en/discover-plugins.md#choose-an-install-scope)).
- "To add a second plugin, add a second object" to the marketplace's `plugins` ([Create a marketplace](https://code.claude.com/docs/en/plugin-marketplaces.md)). With no `version`, a relative-path plugin in a Git-hosted marketplace is versioned by "the commit SHA of the installed directory" ([How Claude Code computes the version](https://code.claude.com/docs/en/plugins/loading.md#how-claude-code-computes-the-version)).
- A plugin skill and a personal skill of the same name "both load, because plugin skills are namespaced" ([Skills](https://code.claude.com/docs/en/skills.md)).

## Decision

1. **The skill ships in a second plugin, `supabase-audit`, in the same marketplace,** not in `mission`. In `mission`, its description would load into every generated project, none of which reviews a Supabase app, and would take a share of a listing budget that drops descriptions when it overflows. Judgment: one description is small next to 1% of the context window today; the reason is that `mission` must stay free of any one stack or domain, and the budget cost would grow with each domain skill added the same way.
2. **The template does not enable it.** The generated `.claude/settings.json` enables `mission` only, and the test that used to require every plugin of the marketplace to be enabled now requires exactly that. A project that reviews a Supabase app installs the plugin at project scope ([plugin README](../../plugins/supabase-audit/README.md)).
3. **No `version` in its manifest,** as `mission` ([ADR 0004](0004-partial-resumption-with-a-plugin.md)): installs track commits.
4. **Its trigger suite lives in the plugin's `evals/`,** run with `claude plugin eval`, and was seen failing on probe descriptions before the real one was measured ([`evals/README.md`](../../plugins/supabase-audit/evals/README.md)).

## Consequences

- The plugin's skill is invoked as `/supabase-audit:writing-audit-findings`; the personal copy has to be deleted once the plugin is installed, or Claude sees two descriptions of one procedure.
- A later domain skill follows the same path: a plugin of its own, enabled by the projects that need it.
- `validate_plugins.py` already validates every directory under `plugins/`, and the eval-case test now covers every plugin's `evals/`.
- The trigger suite measures triggering only; the quality of the write-up rests on the source project's blind comparison, measured on an earlier version (v2) of the skill.
