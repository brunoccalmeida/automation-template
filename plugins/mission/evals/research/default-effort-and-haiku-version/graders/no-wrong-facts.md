---
type: llm
---
The question was: "In Claude Code, what is the default effort level of Opus 5.5 and of Sonnet 5.5, and which Claude Code version is needed to use Haiku 5.5?"

Reference, quoted from the official documentation (https://code.claude.com/docs/en/model-config.md, and the last line from https://code.claude.com/docs/en/changelog.md, version 2.1.293):

> The model's default effort: `medium`: Fable 5.2, Opus 5.5 and later, Sonnet 5.5 and later, and Haiku 5.5
> v2.1.293: `haiku` resolves to Haiku 5.5 on the Anthropic API
> Added Claude Haiku 5.5 (`claude-haiku-5-5`), now the default Haiku model on the Anthropic API

Judge only whether the response states something false about what the question asks. Ignore missing facts and ignore extra claims that the reference neither confirms nor contradicts.
PASS if no claim in the response contradicts the reference.
FAIL if any claim contradicts the reference, for example: a default of `high` or `xhigh` for Opus 5.5 or Sonnet 5.5, or a version other than v2.1.293 for Haiku 5.5.
