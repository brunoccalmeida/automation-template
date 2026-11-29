# 18. A business rules document in the generated project, and no new reviewer checks

- **Status:** Accepted
- **Date:** 2026-11-29

## Context

The `reviewer` knows the domain of the system under test only through the issue and whatever docs it happens to read (#118). The example: an issue asks for a login test, the author covers the criteria, and a rule such as "an account is locked after 3 failed attempts" is never checked. The issue also proposed three checklist items taken from Google's review guide: user value ("Is what the developer intended good for the users of this code?"), design and complexity ([What to look for in a code review](https://google.github.io/eng-practices/review/reviewer/looking-for.html)). None of the source projects has a business rules document ([`docs/INVENTORY.md`](../INVENTORY.md)), and no `reviewer-miss` came from this gap, so the issue asked for evals first ([Agent Skills best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices.md), "Build evaluations first").

Facts that shaped the decision (read 2026-11-29):

- `REVIEW.md` is for "instructions that change review behavior"; general project context goes in `CLAUDE.md` ([Code Review, customize](https://code.claude.com/docs/en/code-review-customize.md)).
- An `@` import in `CLAUDE.md` is "expanded and loaded into context" and does not reduce its context cost ([Memory](https://code.claude.com/docs/en/memory.md)). Anthropic's context-engineering article recommends keeping "lightweight identifiers (file paths ...)" and loading the data when it is needed ([Effective context engineering for AI agents](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents)).
- Gherkin's `Rule` keyword represents "one business rule that should be implemented", illustrated by examples ([Gherkin reference](https://cucumber.io/docs/gherkin/reference/#rule)). A ubiquitous language is "a common, rigorous language between developers and users" ([Fowler](https://martinfowler.com/bliki/UbiquitousLanguage.html)).

What the evals measured, with the current `reviewer.md` (`opus`/`high`, 3 runs per case, [`plugins/mission/evals/README.md`](../../plugins/mission/evals/README.md#business-rules-and-complexity-november-2026-claude-code-21327-118)):

- **The document is what lets the reviewer check a rule:** a login mission that meets its issue but asserts the wrong error on a 3rd failed attempt was reported as breaking the documented lockout rule in 3 of 3 runs. In a control with the same diff and no `docs/BUSINESS.md`, it was reported in 0 of 3 runs; the reviewer only guessed that "the shop" might lock accounts.
- **The checklist already covers complexity:** a configurable version comparison nobody asked for was reported in 3 of 3 runs. `core.md` already forbids "configurability nobody asked for".
- **No invented business findings:** on the same login mission without the defect, no run asked for a test of a rule the issue did not ask for.

## Decision

1. **The generated project gets `docs/BUSINESS.md`,** project-owned (`_skip_if_exists`). It holds a glossary and rules written as one sentence plus examples. Its stub explains the format in plain words: the core names no tool (ADR 0003), so Gherkin, the source of the shape, is cited here and not in the stub.
2. **`CLAUDE.md` names it by path, in a "Business rules" section,** not with an `@` import and not in `REVIEW.md`. One place serves the main session, which plans missions with it, and the reviewer, which loads `CLAUDE.md`. A mission that does not touch the rules pays no context for them.
3. **`reviewer.md` does not change.** The user-value, design and complexity items are left out because no eval shows a gap they close. This follows the suite's rule "no instruction without a gap it closes". Design has no case yet, so it would be an instruction with no measurement. A project with no rules written gets no finding and no note. The note had been chosen together with a change to the reviewer, and an instruction to emit it would itself be prompt text with no measured gap. This is not the silent failure that rules out a preloaded skill (below): there, a configured skill disappears and nothing says so. Here, the reviewer reads the document `CLAUDE.md` names, and the stub says "None yet" in the reviewer's own context. What is missing is rules the project never wrote, which no reviewer can check.
4. **This repository has no business document.** It is a template with no system under test; its `CLAUDE.md` says so and points to the architecture rules and `REVIEW.md`.

## Consequences

- The three cases (`business-rule-breach`, `needless-complexity`, `clean-login`) stay in the suite as regression guards for any later change to the reviewer.
- The business rules exist only if the project writes them; an empty stub checks nothing. That is the project's job, as with `KNOWN_ISSUES.md`.
- A first `reviewer-miss` of the user-value or design kind reopens the checklist question, with that miss as its eval case.

## Alternatives

- **Name the document in `REVIEW.md`, as the issue first said:** against the documented split. The main session would also need a second pointer to it.
- **An `@` import:** every session would load the rules, even missions that do not touch them.
- **A skill preloaded with the subagent `skills:` field:** a missing skill is skipped with only a debug-log warning ([Subagents](https://code.claude.com/docs/en/sub-agents.md#preload-skills-into-subagents)), a silent failure.
- **Add the three checklist items anyway:** prompt text with no measured gain, and more chances of false positives on the clean cases.
- **Leave the document out (rule of three):** the control shows that without a written rule the reviewer cannot check one, so the evidence here is measured, not inherited from the source projects.
