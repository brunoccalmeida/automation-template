# 29. One approval ships a batch of Dependabot pull requests

- **Status:** Accepted
- **Date:** 2026-12-24

## Context

`core.md` said that only the user merges, with `/mission:ship-pr`, which takes one pull request per fresh chat and stops when another one is open. Dependabot opens its updates in batches, so shipping one needed an exception every time ([#209](https://github.com/brunoccalmeida/automation-template/issues/209)). On 2026-12-23 supabase-app-hardening shipped six with such an exception: one fixed a vulnerability its title did not name, one needed a commit of ours, and one was a major version.

Facts, read on 2026-12-24:

- **The metadata of a Dependabot commit can lag behind its text.** The commit of supabase-app-hardening#181 has `dependency-version: 4.39.6` under a text and a title that say 4.39.7.
- **A group's title states no versions** ("bump the all group with 30 updates"), while its commit message has one `` Updates `x` from A to B `` line each ([`message_builder.rb`](https://github.com/dependabot/dependabot-core/blob/main/common/lib/dependabot/pull_request_creator/message_builder.rb), `metadata_links`).
- **Dependabot rebases on its own.** "By default, Dependabot automatically rebases pull requests to resolve any conflicts" ([Managing pull requests for dependency updates](https://docs.github.com/en/code-security/dependabot/working-with-dependabot/managing-pull-requests-for-dependency-updates)). In that batch it rebased three waiting pull requests about two minutes after a merge, with no command.

## Decision

1. **A second command, `/mission:ship-dependabot`, in the `mission` plugin,** which only the user starts. One approval of a table covers the pull requests in it.
2. **A script decides what that approval does not cover,** right before each merge: a major version, a commit that is not Dependabot's, versions other than the approved ones. Each stops for an approval of its own. What the script cannot tell is a stop. A rule with no exceptions belongs in a script, not in the model's reading (`core.md`, "Context and tokens").
3. **The versions compared are those in the text of Dependabot's commit message.**
4. **Auto-merge is off before a branch changes and before a pull request is left open.** `ship-pr` leaves it on after a failed gate, where a green run may merge on its own; in a batch, that would merge a new commit with no check.
5. **`ship-pr` stays the only description of a merge.** The new skill follows its steps and states only the differences, and the rebase procedure moves to a file both read.
6. **The fresh-chat guard covers the new command:** a batch waits for CI once per pull request, so an old conversation is resent more times, not fewer.

## Alternatives

- **Dropping the "one open pull request" stop from `ship-pr`.** It would still need one chat per pull request, and the stop protects the project's own pull requests.
- **Dependabot auto-merge in a workflow** with `dependabot/fetch-metadata`. No one would read the release notes, and the merge is the user's decision.
- **Comparing the diff instead of the versions.** A rebase changes the context and the lockfile of a correct update, so it would stop for nothing (*judgment call*, not measured).
- **A new plugin.** `mission` already carries the merge steps it needs.

## Consequences

- A wrong table can lead to several merges, not one. The stops and the ruleset limit that; the reading of the release notes does not have a gate.
- An indirect dependency resolved differently after a rebase, and not named in the message, is not a stop.
- The script depends on the format of Dependabot's messages, which is not documented. A new format leads to stops, not to merges.
- `core.md` changes, so the projects get the rule through `copier update` and the command through the plugin.
