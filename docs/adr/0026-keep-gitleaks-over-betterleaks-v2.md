# 26. The secret scan stays on gitleaks; Betterleaks v2 is not adopted yet

- **Status:** Accepted
- **Date:** 2026-12-23

## Context

The `secret-scan` job of `core-checks.yml` runs gitleaks 8.30.1 ([ADR 0011](0011-ci-enforcement-as-a-reusable-core-workflow.md)). Its README says that "Gitleaks is feature complete" and that "Future releases will be security patches only"; its author now works on [Betterleaks](https://github.com/betterleaks/betterleaks). #112 set the bar for a move: a stable v2, and a result at least as good as today's.

Measured on 2026-12-23 with the Windows builds of gitleaks 8.30.1 and Betterleaks v2.0.2, both checked against the release's checksums. v2.0.3 was hours short of the 7-day cooldown; what it changes for the scanner is the Dropbox rules ([comparison](https://github.com/betterleaks/betterleaks/compare/v2.0.2...v2.0.3)).

**Detection and false alarms.** 40 random fake secrets of each format, and the full history of six real projects. Two of them carry exceptions that gitleaks loads on its own (`.gitleaks.toml` in doc-intake-pipeline, `.gitleaksignore` in supabase-app-hardening), so both scanners ran on bare clones, where no exception file applies; `gitleaks:allow` comments count for both. Every finding was checked, and all are false: test and example passwords, hashes equal to their own file name, a PostgreSQL privilege string and, for gitleaks only, a key that is public by design.

| | gitleaks | Betterleaks, default | `--confidence=medium` | `--confidence=high` | Without the two password rules |
| --- | --- | --- | --- | --- | --- |
| Keys and tokens, 6 formats | 238/240 | 240/240 | 80/240 | 40/240 | 240/240 |
| Passwords, 2 formats | 77/80 | 80/80 | 0/80 | 0/80 | 0/80 |
| Password in a database URL | 0/40 | 40/40 | 40/40 | 0/40 | 0/40 |
| False alarms in the real projects | 45 | 111 | 34 | 0 | 44 |
| Real projects red with no exception file | 2 of 6 | 6 of 6 | 2 of 6 | 0 of 6 | 2 of 6 |

The last column disables `generic-password` and `generic-credential-uri`.

**Behavior**, on a project generated from this template:

| Case | gitleaks | Betterleaks, default |
| --- | --- | --- |
| Secret committed and then deleted | Fails, value redacted | Fails, value redacted |
| Secret only on another branch | Passes, as intended | Passes, as intended |
| Secret only in a merge commit or in a commit message | Not found | Not found; found with `--include=merges,commit-messages` |
| Secret in a UTF-16 file | Not found | Not found |
| History that cannot be read (missing object, unknown revision) | **Passes** (#221) | Fails |
| Ignore by comment | `gitleaks:allow` | `gitleaks:allow` and `betterleaks:allow` |
| Ignore file | `.gitleaksignore`, read on its own, tied to the commit | `.betterleaksignore`, only with `--ignore-file`, tied to the value; a missing file is an error |
| Requests to other hosts | Not measured | None with the job's command; `--validate` tried `api.github.com` |

## Decision

1. **Keep gitleaks 8.30.1.** No configuration of Betterleaks measured here is at least as good: the default turns the four projects that are clean today red, and each filter that lowers the noise loses kinds of secret gitleaks finds. The closest one, without the password rules, matches gitleaks on noise and on keys and finds no password at all. A gate that is often wrong teaches people to silence it, and test projects, the ones this template generates, are full of fake passwords (*judgment call*).
2. **Fix the pass on an unreadable history in the current job** (#221), since the scanner stays.
3. **Evaluate again on one of these facts:** gitleaks stops getting security patches or has a vulnerability with no fix; Betterleaks lowers the false alarms of its password rules; or a password in a database URL leaks in one of the projects.

## Alternatives

- **Move now and ignore each fake password.** It adds the database URL detection. The first round is 59 distinct values behind the 111 findings, 43 of them the hashes gitleaks flags too, but every new test password fails a pull request until it is ignored.
- **Run both scanners.** The noise of Betterleaks would still decide the gate, with two tools to bump by hand.
- **A Betterleaks configuration of our own.** It could tune the password rules, but the template would then maintain detection rules, and nothing yet shows a need that pays for it.

## Consequences

- The gap stays known: a password in a database URL is not detected.
- A future move is not a version bump. `--log-opts=HEAD` becomes `--revision=HEAD`; `--verbose` has to go, because `-v` now "enables validation and can send credentials to providers" ([v2.0.3 release notes](https://github.com/betterleaks/betterleaks/releases/tag/v2.0.3)); and `.gitleaksignore` and `.gitleaks.toml` are no longer read, so the two projects that have one redo their exceptions ([migration guide](https://github.com/betterleaks/betterleaks/blob/v2.0.3/docs/v2_migration.md)).
- `--redact` in Betterleaks also rewrites the path and the rule name when they contain the secret's text, seen here with example passwords ([betterleaks#696](https://github.com/betterleaks/betterleaks/issues/696)).
- The numbers hold for these versions and these six projects; a new evaluation measures again.
