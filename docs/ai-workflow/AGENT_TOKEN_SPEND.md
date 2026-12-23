# Agent token spend

Why the rules in [`.claude/rules/core.md`](../../.claude/rules/core.md) ("Context and tokens") are what they are, with sources. This file is read on demand; the rules themselves stay short.

## Mental model

Each turn sends the **whole** context to the model again: system prompt, project rules, history and every tool result. Prompt caching makes rereading what did not change cheaper, but does not remove it. So the cost grows with three things:

1. **Always-loaded context** (`CLAUDE.md`, the rules without `paths:` and their `@imports`): paid in every request of every chat.
2. **Conversation length**: everything that comes in (logs, files read, command output) is reread in every following turn.
3. **Extra requests**: subagents, compaction, scheduled tasks.

A long context also **worsens the answer**: a rule lost in a large file is followed less consistently. Saving and quality point the same way.

## Practices and why

| Practice | Why | Source |
| --- | --- | --- |
| Each always-loaded file under 200 lines, holding only what applies to every chat | "Longer files consume more context and reduce adherence"; each `CLAUDE.md`, rules file and import counts as a separate file | [memory][mem] |
| `@import` does not save context | "Imported files are expanded and loaded into context alongside the CLAUDE.md that references them" | [memory][mem] |
| A rule for one part of the code goes in `.claude/rules/` with `paths:` | "A path-scoped rule loads when Claude uses the Read, Write, or Edit tool on a matching file"; rules without `paths:` load at launch | [memory][mem] |
| A rule holds only what the agent could not work out from the code; a rule with no exceptions becomes a test, hook or deny rule, not emphasis (IMPORTANT, capitals) | `CLAUDE.md` "only holds what Claude couldn't work out from the code itself"; "piling on emphasis mostly makes Claude over-apply the rule. If it's a rule that can't bend, turn it into a hook or a deny rule" | [best practices][bp] |
| One mission per chat; `/clear` between unrelated tasks | `/clear` costs nothing; old context is paid in every following message. `/compact` is itself a large request | [costs][costs] · [best practices][bp] |
| After two failed corrections: `/clear` and a better prompt | The third correction is added to a history with two wrong attempts that keep being reread | [best practices][bp] |
| Model chosen at the start of the chat and never changed in the middle; effort may go up for a hard step ("a bug in code you didn't write, a flaky test") and come back after it | "Each model has its own cache", so after a model change the next turn rereads everything at full price. An effort change keeps the cache on Fable 5.1 and later, Opus 5.5 and later, Sonnet 5.5 and later, and Haiku 5.5, with a Claude subscription or an API key; other setups may lose it (the page lists them), and so do most other models | [prompt caching][pc] · [best practices][bp] |
| Filter output at the source: `grep`, `head`, `--jq`, failed-job logs only, files read by range; a command a later step depends on writes to a file, and the file is filtered after its status is checked (`core.md`, `masked-exit-code`) | Output dumped into the context is reread in every turn for the rest of the chat | [costs][costs] |
| Web documentation by section: the list of headings, then, in full, the sections that answer the question and the ones they refer to for it, not the rest of the page; a long read goes to `mission:researcher` | Context is finite, so the aim is "the smallest possible set of high-signal tokens". Reading too little costs too: Anthropic's prompt for reading only "the few lines or the one section you need" cut cost in its tests but "slightly lowered scores on web research", so the sections a decision rests on are read whole (our judgment). A subagent keeps a long read, such as "fetching documentation", out of the chat | [context engineering][ce] · [prompting Opus 5.6][o56] · [costs][costs] |
| A CLI before an MCP server | A CLI adds no tool listing to the context | [costs][costs] |
| A subagent only for parallel independent work, verbose output, or a reviewer that has not seen the code | Each subagent starts from zero (gathers again the context the conversation already had) and adds requests. Delegating does not make the answer better | [best practices][bp] · [costs][costs] |
| After a change of model, audit the instruction files (`/doctor prompt-audit`) for rules written for the old one | A rule written for one model can hurt on the next: "A rule like 'sacrifice grammar' can make Opus 5.6's replies hard to read", and "`/doctor prompt-audit` can find rules like that for you" | [getting the most out of Opus 5.6][g56] |
| Specific requests (file, function, done criterion) | A vague request triggers a wide sweep of the code | [costs][costs] |

## How to measure

Decide with data, not by guess. A change that promises to save tokens is measured before and after, on comparable missions:

- **`/context`**: what takes up the context now (loaded rules, tools, history). Use it to check the real size of the rules.
- **`/usage`**: the session's tokens per model (input, output, cache reads and writes) and the share served from the cache.

Record the before and after, with the date and the mission, in the pull request of the change.

[mem]: https://code.claude.com/docs/en/memory
[costs]: https://code.claude.com/docs/en/costs
[bp]: https://code.claude.com/docs/en/best-practices
[pc]: https://code.claude.com/docs/en/prompt-caching
[ce]: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
[o56]: https://platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6#keep-research-focused
[g56]: https://claude.dev/blog/getting-the-most-out-of-opus-5-6/
