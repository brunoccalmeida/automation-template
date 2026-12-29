# 31. Tests run on every system the project is developed on

- **Status:** Accepted
- **Date:** 2026-12-29

## Context

The maintainer works on macOS and Windows, and CI ran only on Linux. A test that could never pass on macOS was found by hand, after the merge ([#244](https://github.com/brunoccalmeida/automation-template/issues/244)). A written rule alone depends on memory; a job on each system needs no judgment ([#245](https://github.com/brunoccalmeida/automation-template/issues/245)).

Facts, read in the source text on 2026-12-29:

- **Cost.** Standard runners are free in public repositories. In private ones their cost draws from the included usage, and "jobs that run on Windows and macOS runners hosted by GitHub cost more to run than jobs on Linux runners" ([GitHub Actions billing](https://docs.github.com/en/billing/concepts/product-billing/github-actions)). Its table on that date: $0.006 a minute on Linux, $0.010 on Windows and $0.062 on macOS.
- **A matrix behind one check.** `needs.<job_id>.result` is one value for the job, a matrix included ([Contexts](https://docs.github.com/en/actions/reference/workflows-and-actions/contexts#needs-context)), so the gate names the job once.
- **Artifacts.** Two jobs of a matrix cannot upload to the same artifact name ([upload-artifact](https://github.com/actions/upload-artifact#not-uploading-to-the-same-artifact)).
- **Browser dependencies.** `playwright install --with-deps` has a path for Linux and one for Windows, and does nothing more on macOS ([Playwright 1.65.1, `installDeps`](https://github.com/microsoft/playwright/blob/v1.65.1/packages/playwright-core/src/server/registry/index.ts)), so one step serves the three.

## Decision

1. **This repository runs `tests` and `tests/packs` on Linux, macOS and Windows,** the systems it is developed on, with `fail-fast: false`: the other systems' results say whether a failure belongs to one system or to all.
2. **`core.md` has the rule,** naming no stack: CI runs the tests on each system the project is developed on, the gate needs all of them, and an exception states its reason.
3. **The `ts-playwright` pack asks which systems those are** (`ci_systems`) and renders them as the matrix of the `test` job. Linux alone is the default (*judgment call*): the template cannot know that a project is public, so the extra cost is chosen, not inherited.
4. **Only the tests run on every system.** The static checks and the audit of the lockfile stay on Linux, since they read the same files everywhere (*judgment call*).

## Alternatives

- **The three systems by default.** The safest for a public project, but a private one would pay for runners nobody asked for.
- **Linux only, with a comment on how to add a system.** The project would learn about it only by reading the workflow; a question is seen by everyone who generates one.
- **The question in the core.** A project with no pack has no test job to run anywhere; the rule in `core.md` reaches it when it writes one.

## Consequences

- `ci.yml` is rendered once ([ADR 0012](0012-github-files-rendered-by-the-core.md)), so an existing project changes its own workflow, in the issue #245 opened there. `copier update` asks the new question, but the answer does not change its `ci.yml`.
- The gate waits for the slowest system, and for a runner of each. In the first run here, one macOS job waited 15 minutes and was cancelled with "The job was not acquired by Runner of type hosted even after multiple attempts" and a notice of limited macOS arm64 capacity. The gate turns red, as it should, since nothing was tested; running the failed jobs again is the way out.
- The HTML report's artifact name now ends in the runner's name.
