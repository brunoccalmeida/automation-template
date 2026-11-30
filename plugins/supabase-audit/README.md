# supabase-audit

A Claude Code plugin for the security review of a Supabase app's configuration: RLS, grants, functions, auth, keys and platform settings.

| Component | Invoke | What it does |
| --- | --- | --- |
| `writing-audit-findings` skill | `/supabase-audit:writing-audit-findings`, or Claude when a finding is written, rated or re-rated | Writes up one finding or observation for the client's report: OWASP Risk Rating factor scores, a fix direction checked against what depends on it, and each sentence labelled as observed, sourced or judgment |

The skill writes up findings; it does not run the review or fix the code. Its evaluation (a blind comparison against no skill, won 6 of 6, and a trigger test of 20 prompts) is in [supabase-app-hardening#70](https://github.com/brunoccalmeida/supabase-app-hardening/pull/70); this plugin's trigger suite is in [`evals/`](evals/README.md).

## Install in a project

Install it at **project scope**, only in the repositories that review a Supabase app. A plugin's skill descriptions load into every session where it is enabled, and the listing shares a budget of 1% of the context window; when it overflows, the descriptions of the least-used skills are dropped ([Skills](https://code.claude.com/docs/en/skills.md#skill-descriptions-are-cut-short)). At user scope this skill would take a share of that budget in every project on the machine ([Choose an install scope](https://code.claude.com/docs/en/discover-plugins.md#choose-an-install-scope)).

From the project root, then commit `.claude/settings.json`:

```sh
claude plugin marketplace add brunoccalmeida/automation-template --scope project
claude plugin install supabase-audit@brunoccalmeida-plugins --scope project
```

A project generated from the template already registers the marketplace, so only the second command is needed. Updates work as for the [`mission` plugin](../mission/README.md#updates): no `version` in the manifest, so each install tracks a commit.

## A personal copy of the skill

If `~/.claude/skills/writing-audit-findings/` exists, delete it once the plugin is installed. A plugin skill and a personal skill of the same name both load, because the plugin's is namespaced as `supabase-audit:writing-audit-findings` ([Skills](https://code.claude.com/docs/en/skills.md)); Claude would then see two descriptions of the same procedure.
