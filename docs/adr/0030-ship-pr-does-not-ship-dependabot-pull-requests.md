# 30. `ship-pr` does not ship Dependabot pull requests

- **Status:** Accepted
- **Date:** 2026-12-24

## Context

[ADR 0029](0029-one-approval-ships-a-dependabot-batch.md) added `/mission:ship-dependabot` and kept `/mission:ship-pr` working on a single Dependabot pull request, with auto-merge, because the user had reviewed that one (decision 4). Two gaps let it merge versions the user did not review ([#236](https://github.com/brunoccalmeida/automation-template/issues/236)):

- After a rebase it asked for, `ship-pr` compared the titles, and a group's title states no versions.
- During the wait, a rebase Dependabot makes on its own can merge too: auto-merge survives a push by Dependabot (inferred, facts of ADR 0029).

Both were read from the skill's text; no such merge was observed.

## Decision

1. **`ship-pr` stops on a Dependabot pull request** in its first step, before any write, and names `/mission:ship-dependabot`, which ships a single one too. For any other pull request it keeps auto-merge.
2. **The rebase procedure belongs to `ship-dependabot`,** its only user, without the comparison of titles: `dependabot-batch.sh check` compares the versions right before the merge.
3. **`ship-dependabot` turns auto-merge off in every approved pull request before it updates the first one.** It did so only after the rebase, so an auto-merge turned on earlier could merge the rebase with no check.

The principle is one path with one protection (DRY), instead of two to keep equal.

## Alternatives

- **`ship-pr` compares the versions after its rebase.** It leaves the auto-merge gap open. Closing that one means copying the wait, the check and the direct merge of `ship-dependabot`.

## Consequences

- To ship one pull request, `ship-dependabot` reads all the open ones, and a major version asks for a second approval.
- `ship-dependabot` is the only path for Dependabot, and its merges had not run on a real batch when this was decided.
