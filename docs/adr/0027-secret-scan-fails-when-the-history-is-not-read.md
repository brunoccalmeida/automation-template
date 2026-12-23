# 27. The secret scan fails when gitleaks could not read the whole history

- **Status:** Accepted; its known gap on merge commits is closed by [ADR 0028](0028-secret-scan-reads-merge-commits.md)
- **Date:** 2026-12-23

## Context

gitleaks 8.30.1 exits 0 with "no leaks found" when `git` fails under it (#221; upstream [gitleaks#1981](https://github.com/gitleaks/gitleaks/issues/1981) and [gitleaks#2129](https://github.com/gitleaks/gitleaks/issues/2129), both open). The scanner stays ([ADR 0026](0026-keep-gitleaks-over-betterleaks-v2.md)), so the job has to notice.

Facts, from the source at the tag and from probes on Windows on 2026-12-23:

- **Two places lose the error.** In [`sources/git.go`](https://github.com/gitleaks/gitleaks/blob/v8.30.1/sources/git.go), a line on git's stderr that is not in a short list of known warnings ends the reading, and the caller logs `stderr is not empty` and goes on; the exit status of git only reaches a debug line, `command aborted`.
- **A git that succeeds can also cut the scan.** With a warning on stderr and a planted token, 2 of 3 runs said "no leaks found", with 61 commits counted.
- **The commit count is no sign.** It was 150 with an object missing at the start of the history, and 0 for a history of empty commits only.
- **No flag or report field carries the error** ([`cmd/root.go`](https://github.com/gitleaks/gitleaks/blob/v8.30.1/cmd/root.go)).

A check that cannot finish should not pass: [CWE-636](https://cwe.mitre.org/data/definitions/636.html), "Not Failing Securely", is the general form. No standard found speaks of secret scanners in CI; TruffleHog has the same default, and a flag, `--fail-on-scan-errors`, for gates ([README](https://github.com/trufflesecurity/trufflehog#readme)).

## Decision

1. **A shared script, `.github/scripts/scan-secrets.sh`, runs gitleaks and fails on either log line,** with `--log-level=debug` so that the second one is printed. The other debug lines are dropped before anything is shown: they print the text gitleaks decodes, and a base64 token came out in clear in spite of `--redact`.
2. **`tests/test_scan_secrets.py` runs it with the pinned gitleaks,** because the two lines are not a documented interface. The test fails when its version or Linux hash differs from the job's.
3. **A harmless git warning fails the job too:** what comes after it may be unread (*judgment call*).

## Alternatives

| Alternative | Why not |
| --- | --- |
| Run `git log -p HEAD` first and check its exit status | Another process: it misses a warning from a git that succeeds and a git that dies only during the scan |
| Fail on 0 commits scanned | Misses a failure halfway, and rejects a history of empty commits |
| `git fsck` or `git rev-list --objects` first | Checks the objects, not the scan; same gaps as the first row |
| `git log -p \| gitleaks stdin` with `pipefail` | Findings lose the commit and the path, so `.gitleaksignore` and path rules stop working |
| Wait for a fix or patch gitleaks | The fixes proposed upstream are open pull requests, and a build of our own would have to be maintained |

## Consequences

- A gitleaks bump changes the workflow and the test together, and the test says whether the two lines still exist.
- `test` downloads gitleaks, so it needs network access.
- **Known gaps:** gitleaks also stops, with no sign, at a diff its parser rejects (seen only with a diff malformed by hand), and it does not read merge commits (#223).
