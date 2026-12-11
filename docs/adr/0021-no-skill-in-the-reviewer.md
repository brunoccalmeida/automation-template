# 21. The reviewer loads no skill; its knowledge comes from the project's files

- **Status:** Accepted
- **Date:** 2026-12-11

## Context

`mission:reviewer` is the last check before every pull request, in this repository and in every project that enables the plugin. It has a six-item checklist, `tools: Read, Grep, Glob`, and no `skills`. The project's rules reach it through `CLAUDE.md` (with what that file imports) and `REVIEW.md`, and its business rules through `docs/BUSINESS.md` ([ADR 0018](0018-business-rules-document-in-the-generated-project.md)). #154 asked whether one or more skills would improve it, and compared the reviewer with current industry practice first. The evidence is in the [spike report](../spikes/2026-12-11-reviewer-agent-practices.md), read 2026-12-11:

- **No source measures a gain from skills in a code reviewer.** The sources checked were papers, benchmarks, company engineering reports and product docs. The context ablations that exist cover retrieved code and examples, not rules, and their gains are small or inconsistent.
- **Anthropic's own review plugin uses no skills.** The official `code-review` plugin reaches its modular knowledge through the `CLAUDE.md` files on the changed paths.
- **Products load knowledge on demand only when it is narrow or large.** Copilot `applyTo`, Codex nested `AGENTS.md` and Greptile `.greptile/` use it for knowledge that applies to some paths or changes only. The reviewer's checks are universal and short.
- **The project's files already carry domain knowledge to the reviewer.** In the eval suite, the planted business-rule defect was found 3/3 with `docs/BUSINESS.md` and 0/3 without it ([evals](../../plugins/mission/evals/README.md)).
- **The mechanism is underdocumented.** A subagent's `skills` field preloads the full skill content. The docs do not say how a plugin skill is named in that field, or whether a plugin agent can preload a skill from its own plugin ([sub-agents](https://code.claude.com/docs/en/sub-agents.md)).

## Decision

The reviewer gets no `skills` field and no `Skill` tool. Knowledge it needs reaches it through the project's files:

- `CLAUDE.md` for the project's rules;
- `REVIEW.md` for review-only checks and exclusions;
- `docs/BUSINESS.md` for business rules.

A domain skill stays in a plugin of its own, as [ADR 0019](0019-domain-skills-in-a-plugin-of-their-own.md) decided.

## Consequences

- No measurement is spent on a skill arm until a gap exists. The candidate changes the research did find are tracked as issues instead: the eval suite's statistics and judge, harder cases, a verification step, a pseudo-tested case, and the reviewer on `fable`/`high`.
- **Revisit when either of these happens:**
  - a `reviewer-miss` is traced to domain or path-specific knowledge that `CLAUDE.md`, `REVIEW.md` and `docs/BUSINESS.md` cannot hold, for example because it is too large to load in every review;
  - Claude Code documents how a plugin agent preloads a plugin skill, and a measured reviewer gap exists that a skill would close.

  Either way, the skill is measured as an arm of the eval suite before it is adopted.
