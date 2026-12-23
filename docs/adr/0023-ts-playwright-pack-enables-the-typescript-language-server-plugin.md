# 23. The ts-playwright pack enables the TypeScript language server plugin

- **Status:** Accepted; the install command quoted in Context is no longer the one in the generated README: since 2026-12-22 it installs the server alone, after `npm ci`, because an unpinned global `typescript` is now version 7, which the server cannot load ([#205](https://github.com/brunoccalmeida/automation-template/issues/205))
- **Date:** 2026-12-12

## Context

In a project generated with the `ts-playwright` pack, the agent sees a type error only when it runs `npm run check` or the pre-commit hook (#115, moved from playwright-qa-starter-kit#27). uat-automation-framework enables the official `pyright-lsp` plugin for the same reason (UAT#63, its `docs/ai-workflow/AGENT_TOKEN_SPEND.md`), and [`docs/INVENTORY.md`](../INVENTORY.md) lists the LSP plugin as a pack piece; no TypeScript source project enables `typescript-lsp`.

Facts from the Claude Code docs, read 2026-12-12:

- A code intelligence plugin gives Claude the errors and warnings the server reports "each time Claude edits or writes a file the server handles", and a read-only `LSP` tool for definitions, references and types ([Code intelligence](https://code.claude.com/docs/en/plugins/code-intelligence.md), [Tools reference, "LSP tool behavior"](https://code.claude.com/docs/en/tools-reference.md#lsp-tool-behavior)).
- The plugin does not install the server: for TypeScript, `npm install -g typescript-language-server typescript`, then `/plugin install typescript-lsp@claude-plugins-official` (Code intelligence). Committing the plugin in `.claude/settings.json` "turns the plugin on for your collaborators but doesn't download it"; each one runs `claude plugin install <name>@<marketplace> --scope project` once per clone ([Choose an install scope](https://code.claude.com/docs/en/plugins/install.md#choose-an-install-scope)).
- In cloud sessions, Claude Code does not start plugin language servers (Code intelligence).

Issue reports on GitHub, not official docs: on Windows the server failed to start with `ENOENT`, because npm installs it as a `.cmd` shim ([anthropics/claude-code#34721](https://github.com/anthropics/claude-code/issues/34721), [#17312](https://github.com/anthropics/claude-code/issues/17312)); the reports run from v2.1.78 to v2.1.161 and the chain ends in closed issues with no confirmed fix.

Probe on 2026-12-12, Windows 11, Claude Code 2.1.327, `typescript-language-server` 6.1.0 installed with npm (a `.cmd`/`.ps1` shim), in a project generated with the pack:

- `claude plugin details typescript-lsp@claude-plugins-official`: "LSP servers (1) typescript (no model context cost)", "Always-on: ~0 tok".
- `claude -p` appended `export const lspProbe: number = "not a number";` to `src/config/env.ts`. The debug log shows the server started and initialized in 125 ms, with no `ENOENT`; the agent received `✘ [Line 33:14] Type 'string' is not assignable to type 'number'. [2322] (typescript)` with no command run, and the `LSP` tool's hover returned `const lspProbe: number`. The diagnostics arrive about 2 s after the edit and reach the agent on its next turn: a first `-p` run that ended right after the edit received none.

## Decision

1. **The pack enables `typescript-lsp@claude-plugins-official`** in the generated `.claude/settings.json`. That file stays template-owned and becomes `settings.json.jinja`: the entry renders only with `pack == 'ts-playwright'`, so the core render still names no stack ([ADR 0003](0003-stack-agnostic-core-defines-contracts.md)).
2. **The generated README carries the two per-machine steps** (the server, then the plugin at project scope) and what happens without them.
3. **This repository keeps the same file as the core render:** the identity test compares the rendered core copy of an adopted `.jinja` source with this repository's file.

## Alternatives

- **Reject until a TypeScript project adopts it.** The value is proven by the UAT with the same mechanism, and the probe proves it works for TypeScript on the generated project; waiting adds no evidence.
- **Block on the Windows reports.** The probe does not reproduce them on the version in use; a block would wait on an event nothing signals.
- **Enable it in the pack's README only, without the setting.** Every collaborator would have to enable it by hand; the setting enables it for everyone, and adds ~0 tokens at session start. The diagnostics added after each edit of a TypeScript file are a per-edit cost that was not measured; they hold only the errors the server reports for that file.

## Consequences

- Each person runs two commands once per machine and clone; without them `/plugin` lists the plugin under Errors and each `LSP` tool call on a TypeScript file returns an error ([Plugin troubleshooting](https://code.claude.com/docs/en/plugins/troubleshooting.md), Tools reference); the diagnostics stop, and `npm run check` still catches the type errors.
- [ADR 0009](0009-contracts-as-copier-answers-and-a-shared-harness.md), item 3, and [ADR 0019](0019-domain-skills-in-a-plugin-of-their-own.md), item 2, now hold for the core render: a pack may add its own plugin to the generated file.
- An existing pack project gets the setting on its next `copier update`, but not the install steps: its README is project-owned (`_skip_if_exists`), so the project copies the two commands into it by hand.
- If the Windows `ENOENT` returns on a later Claude Code version, the probe above is the test to repeat.
