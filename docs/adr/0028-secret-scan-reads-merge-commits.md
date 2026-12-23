# 28. The secret scan reads merge commits

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

A secret typed while resolving a conflict exists only in the merge commit, and `secret-scan` answered "no leaks found" (#223). gitleaks 8.30.1 reads the output of `git log -p -U0` ([`sources/git.go`](https://github.com/gitleaks/gitleaks/blob/v8.30.1/sources/git.go)), and git shows no diff for a merge commit unless a `--diff-merges` format is given ([git-log](https://git-scm.com/docs/git-log)).

Probed on Windows on 2026-12-23 with gitleaks 8.30.1 and git 2.52.0. Findings per format, for one planted token; the time is one run on the history of [pallets/click](https://github.com/pallets/click) at `656c391` (3,439 commits, 1,229 merges, none with three or more parents):

| `--diff-merges` | Conflict resolution | Token already in a merged branch | Token added to a merge of four parents | Time |
| --- | --- | --- | --- | --- |
| none (before) | 0 | 1 | 0 | 1.6 s |
| `remerge` | 1 | 1 | **0** | 3.3 s |
| `first-parent` | 1 | 2 | 1 | 2.3 s |
| `separate` (`-m`) | 2 | 2 | 4 | 3.1 s |

- **`remerge` skips merges of three or more parents.** Git prints "Skipping remerge-diff for octopus merges" on its standard output and goes on ([`log-tree.c`](https://github.com/git/git/blob/v2.52.0/log-tree.c)), so gitleaks reports nothing.
- **gitleaks reads the extra `remerge CONFLICT` lines.** The token was found after modify/delete, binary and rename conflicts too.
- **A repeated finding is not only noise.** A `.gitleaksignore` fingerprint names the commit, so `first-parent` reports a finding that was already triaged again, under the merge commit, and the job fails.

## Decision

`scan-secrets.sh` runs gitleaks twice, and either scan fails the job:

1. **`--diff-merges=remerge HEAD`**, the whole history: for a merge, only what its commit changed on top of what git merges by itself.
2. **`--min-parents=3 --diff-merges=first-parent HEAD`**, only the merges the first scan skips.

## Alternatives

| Alternative | Why not |
| --- | --- |
| `remerge` alone | A secret in a merge of three or more parents passes with no sign |
| `first-parent` alone | One scan and faster, but it repeats the findings of every merged branch and undoes a triage by fingerprint |
| `separate` | The same, once per parent |
| `combined`, `dense-combined` | gitleaks finds nothing in that format (`--cc`, probed in #223) |

## Consequences

- The second scan took 0.7 s on the same history, so the job goes from 1.6 s to about 4 s there.
- In a merge of three or more parents, a finding of a merged branch is reported twice, and a fingerprint has to name both commits.
- An unknown format makes git fail, and the job with it ([ADR 0027](0027-secret-scan-fails-when-the-history-is-not-read.md)), so a git without `remerge` does not pass in silence.
- Git says the output of `--diff-merges` "is subject to change" ([git-log](https://git-scm.com/docs/git-log)); `tests/test_scan_secrets.py` runs the real git and gitleaks and would show it.
- The scan still runs after the push: it detects a leaked key, which has to be revoked, and does not prevent the leak.
