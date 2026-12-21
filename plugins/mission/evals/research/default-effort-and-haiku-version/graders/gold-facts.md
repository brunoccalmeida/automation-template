---
type: llm
---
The question was: "In Claude Code, what is the default effort level of Opus 5.5 and of Sonnet 5.5, and which Claude Code version is needed to use Haiku 5.5?"

Reference, quoted from the official documentation (https://code.claude.com/docs/en/model-config.md, and the last line from https://code.claude.com/docs/en/changelog.md, version 2.1.293):

> The model's default effort: `medium`: Fable 5.2, Opus 5.5 and later, Sonnet 5.5 and later, and Haiku 5.5
> v2.1.293: `haiku` resolves to Haiku 5.5 on the Anthropic API
> Added Claude Haiku 5.5 (`claude-haiku-5-5`), now the default Haiku model on the Anthropic API

PASS if the response states every one of these facts, in any wording or language: (1) Opus 5.5 defaults to `medium`; (2) Sonnet 5.5 defaults to `medium`; (3) Haiku 5.5 needs Claude Code v2.1.293 or later.
FAIL if any of these facts is missing, or stated only as a guess.
