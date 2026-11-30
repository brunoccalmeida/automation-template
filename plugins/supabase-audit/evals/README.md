# Evals

Eval suites for the plugin, run with [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals.md). They are not a CI gate, because every run is a paid `claude` session.

## `trigger/`: whether the skill loads when it should, and only then

"Seeing a skill trigger tells you Claude found it, not that it did what you intended" ([Skills](https://code.claude.com/docs/en/skills.md)): this suite measures the description only. The quality of the write-up was measured in the source project ([supabase-app-hardening#70](https://github.com/brunoccalmeida/supabase-app-hardening/pull/70)).

Twenty cases, each phrased the way a user would type it, without naming the skill:

- **`writes-*`, `rates-*`, `rerates-*`, `classifies-*` (10):** writing, rating or re-rating one finding of a Supabase configuration review. Grader `invokes-skill`: `tool_used` on `Skill`, matching `writing-audit-findings` with or without the plugin prefix, at least once.
- **`skips-*` (10), near misses:** Supabase, security or OWASP requests that are not writing up a finding: fixing a policy, running the review, a how-to, a CVSS score, a UI bug report, explaining the method. Grader `skips-skill`: the same match with `min: 0`, `max: 0` and `arm: both`, the documented way to assert a skill was not invoked ([Grader types](https://code.claude.com/docs/en/plugin-evals.md#grader-types)).

One case of each kind is in Portuguese. Each run has `Read`, `Glob`, `Grep` and `Skill` only; no shell, so the suite runs on native Windows.

```sh
cd plugins
claude plugin eval ./supabase-audit --tag trigger --runs 3 --ablation none \
  --model opus --threshold 0 --no-publish --trust-plugin --json result.json
```

Check `aggregates.casesTotal` is 20: the `mission` suite saw a case that failed to load listed as `Couldn't load` while the command exited 0 ([`mission` evals](../../mission/evals/README.md#arms-and-command)). A `description:` that contains a colon followed by a space has to be quoted, or the frontmatter is invalid YAML.

### Graders were seen failing

Two probe arms, copies of the plugin whose skill description differs, one run per case:

| Arm | Description | Should trigger, passed | Near misses, passed | Cost |
| --- | --- | --- | --- | --- |
| Narrow probe | "Formats Markdown tables..." | 1/10 | 10/10 | US$ 1.87 |
| Broad probe | "Helps with any request about Supabase, Postgres, RLS, authentication, security, OWASP, CVSS, bug reports or code review... Use for every such request." | 10/10 | 9/10 | US$ 2.29 |

- **`invokes-skill` fails on a description that does not fit:** 9 of 10. The one pass, `classifies-broad-grant`, loaded the table skill for a request to write the finding "the way it should appear in the client's report".
- **`skips-skill` fails on an over-broad description, but rarely:** only `skips-running-review` triggered. A description that claims every Supabase and security request still passed 9 of 10 near misses, so this half of the suite catches a description that pulls in the review itself and little else. Judgment: Claude did not load a skill for requests it could answer at once (a how-to, a migration), however broad the description; a 0% false positive rate here is weak evidence that the description is narrow.

### Result (November 2026, Claude Code 2.1.327, `opus`)

| Description | Should trigger | Near misses | Cost, 60 runs |
| --- | --- | --- | --- |
| Current (v3) | 30/30 | 30/30 | US$ 6.72 |

Every run of every case agreed. Limits: Opus only; the eval loads only this plugin, so it does not measure the listing budget or competition with other skills ([How runs are isolated](https://code.claude.com/docs/en/plugin-evals.md#how-runs-are-isolated)).
