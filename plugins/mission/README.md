# mission

A Claude Code plugin for working in **missions**: one GitHub issue per chat, a Definition of Done checked before the pull request, a read-only reviewer that compares the diff with the issue, and a merge decided by the branch ruleset through native auto-merge.

| Component | Invoke | What it does |
| --- | --- | --- |
| `close-mission` skill | `/mission:close-mission`, or Claude when the implementation is ready | Definition of Done: gates green, issues up to date, session summary, reviewer, pull request carrying the mission record |
| `ship-pr` skill | `/mission:ship-pr [pr-number]`, by the user only, as the first message of a fresh chat | Turns on squash auto-merge pinned to the head SHA, waits for the outcome, then confirms the issues the pull request closes and ends the mission |
| `reviewer` agent | `mission:reviewer`, called by `close-mission` | Reviews the mission diff against its issue and against what no automated gate covers |
| `researcher` agent | `mission:researcher`, called by the main session | Answers a factual question from primary sources (official documentation, papers, reports), quoting the source text it read, with URLs; the decision stays with the caller. See [The researcher reads the source text](#the-researcher-reads-the-source-text) |
| Researcher Bash guard (hook) | Runs by itself before every Bash call | Lets `mission:researcher` run only `scripts/fetch-source.sh`; leaves every other Bash call alone |
| Fresh-chat guard (hook) | Runs by itself when `/mission:ship-pr` is typed | Blocks `/mission:ship-pr` in a chat that already has conversation; see [Ship in a fresh chat](#ship-in-a-fresh-chat) |
| Version check (hook) | Runs by itself when Claude Code starts | Warns when the installed plugin is not the published one; see [Updates](#updates) |
| Template check (hook) | Runs by itself when Claude Code starts, and on `/clear` | Warns when a project generated with Copier is behind the latest release of its template; see [Warning when the project is behind its template](#warning-when-the-project-is-behind-its-template) |

The plugin is the same for every project: it carries no per-project variables. It names **contracts**, and each project declares the real command or value behind each contract in its own rules, as described below.

## What a project must provide

The project is a Git repository, and `git` is on the `PATH` of every machine that works on it: missions run on branches, commits and pull requests, so the plugin's scripts do not check for it.

### 1. A contract table in its rules

Add this table to the project's always-loaded rules (the file `CLAUDE.md` imports, or `.claude/rules/`), so both the main session and the reviewer see it. The first column holds the contract names exactly as written here; the heading and the other columns may be in the project's language. The values below are an example taken from a Playwright project: the skills and the agent never name a tool, and this README does only to show what a filled-in table looks like.

```markdown
## Contracts

| Contract | Value |
| --- | --- |
| `check` | `npm run check` |
| `test` | `npx playwright test` |
| `smoke` | `npx playwright test --grep @smoke` |
| `main-branch` | `main` |
| `gate` | `ci-passed` |
| `session-summary` | `docs/PROJECT_SESSION_SUMMARY.md` |
```

| Contract | Required | Meaning | Used by |
| --- | --- | --- | --- |
| `check` | Yes | Static gates: lint, types, formatting | `close-mission` (gates), `ship-pr` (after resolving a `DIRTY` conflict), `reviewer` (what to ignore) |
| `test` | Yes | The whole suite, with any precondition it needs to run as in CI (a service started, an environment variable set) | `close-mission`, `ship-pr` (after resolving a `DIRTY` conflict) |
| `smoke` | No | The system under test is reachable and the pipeline works end to end | `close-mission`, when present |
| `main-branch` | Yes | The branch pull requests merge into | `close-mission`, `ship-pr` |
| `gate` | Yes | Name of the single check run the ruleset requires, which aggregates the others | `ship-pr` |
| `session-summary` | Yes | Path of the file that holds the project's state between chats | `close-mission` |

When a contract the skill needs is missing, the skill stops and asks instead of guessing.

### 2. Repository settings

`ship-pr` and `close-mission` rely on these GitHub settings:

- **Squash merging** allowed, with the **pull request title and description** as the default commit message (`squash_merge_commit_message` = `PR_BODY`). The mission record lives in the pull request body, and this setting is what writes it into the main branch's history.
- **Auto-merge** allowed.
- A **ruleset** on the main branch that requires the `gate` check, an up-to-date branch and linear history.
- Labels `priority: P0`, `priority: P1` and `priority: P2`, and `reviewer-miss` (see [Measure the reviewer](#measure-the-reviewer)).

### 3. Optional: `REVIEW.md` at the repository root

Project-specific review checks go in `REVIEW.md` at the repository root, free-form Markdown, the file Anthropic's [Code Review](https://code.claude.com/docs/en/code-review-customize.md) reads for review-only instructions. The `reviewer` agent reads it when it exists and treats it as additions to its own list and as things to skip. Keep general project rules in `CLAUDE.md`, which the reviewer already loads. Example, from the same Playwright project:

```markdown
# Review instructions

## Always check

- Waits use web-first assertions; a response wait is registered before the action that triggers it.
- Each test creates its own data in the shared environment.

## Do not report

- Anything `tsc`, ESLint and Prettier already enforce.
```

## Measure the reviewer

The reviewer is a gate, and a gate is trusted only after it is seen rejecting what it should. Its errors are therefore recorded, so a change to the reviewer (prompt, `REVIEW.md`, model) can be measured instead of guessed:

- **Every mission records them.** `close-mission` writes the reviewer's findings into the pull request body in three lists, after the author's own **self-check** list ([Author errors](#author-errors)), each saying "none" when empty: fixed, **false positives** (findings discarded, each with the reason) and **false negatives** (defects the reviewer let through although its checklist or `REVIEW.md` covered them).
- **A defect found after a merge gets the `reviewer-miss` label.** The issue (or pull request) that fixes it carries the label and links the pull request of the mission that shipped the defect, whether the current mission fixes it or opens it as a new issue. Create the label in the project; each `reviewer-miss` is a candidate for a new eval case.
- **The reviewer reads the commit messages.** `close-mission` hands it the branch's commit messages followed by the diff, because the reviewer checks there how the RED was seen and has no shell to run `git log`.

The answer key built from these records lives in [`evals/review/`](evals/README.md#review-whether-the-reviewer-finds-what-it-should): real merged missions, some with one planted defect and some clean.

### Anthropic's native reviewers

Anthropic ships its own reviewers. None of them replaces the `reviewer` agent, and none is part of the cycle for now ([#54](https://github.com/brunoccalmeida/automation-template/issues/54); documentation read in November 2026, Claude Code 2.1.327; the two `/code-review` rows read again on 2026-12-21, Claude Code 2.1.354, [#197](https://github.com/brunoccalmeida/automation-template/issues/197)):

| Reviewer | What it checks | Why it is not in the cycle |
| --- | --- | --- |
| `/code-review` (local) | "looks for correctness bugs", following `CLAUDE.md` and, since Claude Code 2.1.333, the root `REVIEW.md` of the `origin` remote's default branch, "as of your last fetch" ([What the review reads and edits](https://code.claude.com/docs/en/code-review-local.md#what-the-review-reads-and-edits)) | The page says nothing of the issue or the commit messages, so nothing documents a check of scope against the issue or of the RED record. Whether it would add correctness findings the `reviewer` misses was not measured: the answer key would need a scaffold that commits the base and leaves the diff uncommitted. Costs nothing apart: it "counts toward your plan's usage or API billing the same way the rest of the session does", and runs unattended with `-p`, which returns the findings in the reply |
| `/code-review ultra` | The same, with every finding "independently reproduced and verified", in a cloud sandbox ([Ultrareview](https://code.claude.com/docs/en/ultrareview.md)) | Its page says nothing of the issue or the commit messages either, nor of `CLAUDE.md` or `REVIEW.md`. Bills usage credits after 3 one-time free runs on Pro, Max and Ultra, "typically $5 to $25" a review; `claude -p '/code-review ultra'` does not return the findings |
| Code Review (managed, on the pull request) | Correctness, `CLAUDE.md` and `REVIEW.md` ([Code Review](https://code.claude.com/docs/en/code-review.md)) | "Plans: Team and Enterprise", billed on usage credits; the docs do not say it reads the issue or the commit messages |
| GitHub Action running the `code-review` plugin | Whatever the prompt asks; follows `CLAUDE.md` ([GitHub Actions](https://code.claude.com/docs/en/github-actions.md)) | Adds a GitHub Actions run to every pull request for a review of the same kind as `/code-review`; the docs do not say it reads `REVIEW.md`. Runs unattended on `pull_request` when the workflow gives a `prompt`, and each run "consumes two kinds of resources": GitHub Actions minutes and tokens, which with `CLAUDE_CODE_OAUTH_TOKEN` "use your Claude subscription instead of API billing" ([Manage costs](https://code.claude.com/docs/en/github-actions.md#manage-costs)). Not measured for the same reason as `/code-review`, whose skill it runs |

So the `reviewer` agent keeps the checks no native reviewer documents (scope against the issue and the RED record). `REVIEW.md` is no longer one of them, since the local `/code-review` and the managed Code Review follow it; the decision of #54 stands on the other two. Reopen the question if a `reviewer-miss` turns out to be a correctness bug that `/code-review` would have caught, or if the project moves to a Team or Enterprise plan.

### A reviewer of our own on the pull request

A second agent that reviews the open pull request would add nothing to the `reviewer`, so the cycle has none ([#56](https://github.com/brunoccalmeida/automation-template/issues/56), November 2026). It would read the same diff with the same model, so it would share the `reviewer`'s blind spots, and what only the pull request stage sees is already covered by a step of the cycle:

| Only on the pull request | Covered by | Evidence |
| --- | --- | --- |
| The body, which becomes the squash message when the repository uses `PR_BODY` ("default to the pull request's body", [Update a repository](https://docs.github.com/en/rest/repos/repos?apiVersion=2022-11-28#update-a-repository)) | `ship-pr` step 3 (review the body before the merge) and step 5 (closing references, checked against the issues' state) | A missing closing keyword (kit#51 left #15 open), the case step 5 was written for; and a stray one, quoted for an issue the PR only referenced, which closed [#82](https://github.com/brunoccalmeida/automation-template/issues/82) and [#91](https://github.com/brunoccalmeida/automation-template/issues/91): [Closing keywords in the mission record](#closing-keywords-in-the-mission-record) |
| The squash title (`PR_TITLE`: "default to the pull request's title") | `ship-pr` step 3 (review the title before the merge) | None known |
| CI on the head SHA | The `gate`, read by SHA in `ship-pr` step 4 | |
| Commits after the review (fixes of its findings) | `check` and `test` run again (`close-mission` step 5) | In this repository, both `reviewer-miss` issues ([#39](https://github.com/brunoccalmeida/automation-template/issues/39), [#51](https://github.com/brunoccalmeida/automation-template/issues/51)) came from the reviewed diff, not from a later fix |
| A merge of the main branch to resolve `DIRTY` (on a Dependabot PR only when its `gate` failure needs a commit Dependabot cannot make or the branch already has a commit that is not Dependabot's; otherwise `ship-pr` asks Dependabot to rebase it, and updates a `BEHIND` branch itself after two ignored commands) | `check` and `test` run again (`ship-pr` step 2) | Rare: 3 in the 180 pull requests merged in the four projects using the plugin (kit#46, nextjs#54, UAT#154), two of them only in the session summary |

The evidence is thin, and the decision rests on the argument above, not on it: the `reviewer-miss` label exists only in this repository, since [#38](https://github.com/brunoccalmeida/automation-template/issues/38) (9 pull requests by #56), most of the 180 were merged before the `reviewer` existed, and the `reviewer` never reads the body, so a defect only in a body would hardly be labeled as its miss. Reopen the question if, in any project, a defect found after a merge comes from something only the pull request held (the body, a commit pushed after the review, a conflict merge), labeled or not, or if conflict merges become common, for example if more than one pull request is open at a time.

## Author errors

The reviewer catches the author's errors, but a catch prevents nothing: the same class came back mission after mission. So each error found at close becomes a decision about a guard ([#62](https://github.com/brunoccalmeida/automation-template/issues/62)). Practice taken from postmortems: "All action items are assigned a priority level", and "Without a formal tracking process, action items from postmortems are often forgotten" ([SRE Workbook, Postmortem Culture](https://sre.google/workbook/postmortem-culture/)); "For a rule you don't want left to Claude's judgment, use a hook, a deny rule, or a managed setting" ([Claude Code, Best practices](https://code.claude.com/docs/en/best-practices.md#enforce-the-rules-that-cant-have-exceptions)).

- **Format.** In the pull request body, each item of the **self-check** and **fixed** lists ends with `class: <class>; action: <action>`. The action is `guard: <what>`, an issue with its priority, or `none: <why>` (`close-mission` step 6).
- **Guard by cost, no fixed threshold.** An error a machine can check with no exceptions gets a test or hook on its first occurrence. A judgment error gets a rule or skill step on its second, and the step names the class: a generic checklist did not improve security review beyond telling the reviewer what to focus on ([Braz et al., ICSE 2022](https://arxiv.org/html/2202.04586): "The presence of a security checklist does not significantly improve the outcome further"). `REVIEW.md` is the weakest place, used only when nothing else fits. No primary source sets a recurrence threshold, so this rule is judgment.
- **Expiry.** A guard that costs context (a rule, a skill step, a `REVIEW.md` line) is reviewed when its class appears in none of the last **15** merged pull requests that record classes, or when it fires when it should not: a self-check flag that led to no change goes in the self-check list as an item that starts with `dismissed: <class>` (the count reads it only there), and the guard is reviewed when those pull requests hold more dismissals than catches of its class. A flag is a dismissal when it led to no change, even if it was correct, such as a `git grep` hit in a history section kept on purpose: Google's static analysis counts "an issue" as an "effective false positive" "if developers did not take some positive action after seeing the issue" ([Software Engineering at Google, ch. 20](https://abseil.io/resources/swe-book/html/ch20.html), "Focus on Developer Happiness"). A check that flagged nothing (a clean `git grep`, an acceptance criterion met) is not an entry: it is a true negative, and noise is measured over flags only, as precision is "the proportion of all the model's positive classifications that are actually positive" ([Google ML Crash Course](https://developers.google.com/machine-learning/crash-course/classification/accuracy-precision-recall)). Before [#151](https://github.com/brunoccalmeida/automation-template/issues/151) and [#136](https://github.com/brunoccalmeida/automation-template/issues/136), clean results were written as `dismissed`, and the count read the check working as noise. `close-mission` step 6 runs the count. This follows the memory literature's "expiration policies (retire unvalidated reflections after a set period)" ([arXiv 2603.07670](https://arxiv.org/html/2603.07670), §9.3). A test or hook does not expire by absence: it stops its class before any list can see it, and costs no context. It is fixed or removed when it fails a correct change.
- **Why 15** (estimate): the rarest class with a guard, `scope-gap`, was in 7 of the 37 reviewed pull requests of the baseline, with gaps of up to 6 between occurrences. At that rate, 15 pull requests without it happen by chance about 4% of the time (0.81^15, independence assumed), against 12% for 10. A false alarm costs a mission, and a useless step costs a few lines of context per close, so the lower false-alarm rate wins.
- **No lessons file.** The classes live here and the checks in `close-mission`, which load only at close. A file of lessons loaded into every session would repeat the [Memory](https://code.claude.com/docs/en/memory.md) caveat: `CLAUDE.md` is context, not enforced configuration.

Classes, counted once per pull request in the baseline: the "fixed" lists of the 34 merged pull requests in this repository that had one, of the 37 reviewed up to [#95](https://github.com/brunoccalmeida/automation-template/pull/95); #53, #90 and #93 fixed nothing (per-PR table in #62's pull request):

| Class | What it is | Baseline | Guard |
| --- | --- | --- | --- |
| `unverified-claim` | A fact about a tool, a run, a probe or a count written without the source, run or output that shows it, or an inference worded as documented | 18 | `close-mission` step 5 check (since #62) |
| `stale-sibling` | A change not carried to every place that describes the changed thing: summary row, README, ADR, issue body, label, count, path, link | 13 | `close-mission` step 5 check (since #62), kept in #151: over the 111 reviews with a self-check list in the [retrospective](../../docs/spikes/2026-12-12-reviewer-findings-retrospective.md) (section 6) it caught 52 times before the reviewer, and its 33 dismissals were 13 clean results, 19 hits kept on purpose and 1 catch under the wrong word; narrowed in [#186](https://github.com/brunoccalmeida/automation-template/issues/186): in the 12 pull requests merged from #169 (2026-12-12) to #184 (2026-12-21), which include #187, 9 `dismissed` (one each in 9 of them) against 6 catches in 4 (#172, #176, #180, #187); 8 were dated text kept on purpose (3 in `docs/spikes/`, 1 in an eval README, 2 in ADRs, 2 in the session summary), 1 a clean grep still written as a dismissal (#173), none noise; so the grep now leaves out folders of dated records only, as Tricorder fixes a noisy check before it disables one ("will disable analyzers if they don't work to address problems and improve the 'not useful' rate", [Software Engineering at Google, ch. 20](https://abseil.io/resources/swe-book/html/ch20.html), "Integrated Feedback Channels"); that removes the 3 in `docs/spikes/`, and the dated text in mixed files stays a known cost of the check; [#191](https://github.com/brunoccalmeida/automation-template/issues/191) then moved the session summary's release history to the release notes and the pull requests that recorded each release, and made two hits dated by their form, kept with no self-check entry: the body of an Accepted or Superseded ADR the diff does not add, outside its Status line (an accepted ADR is immutable and a new one supersedes it, [AWS Prescriptive Guidance, ADR process](https://docs.aws.amazon.com/prescriptive-guidance/latest/architectural-decision-records/adr-process.html)) and a value stamped with the date or version of the run it records; a broken relative link in this repository fails `tests/test_repository_docs.py` |
| `red-not-seen` | An assertion, test or gate trusted without being seen failing on its own, or seen with no record; a test that can pass for the wrong reason, or fail for the wrong reason, which hides a fix behind a strict expected failure (state left by an interrupted run, for example) | 13 | `close-mission` step 5 check (since #62; since #142 it also covers the assertions an audit mission records as proven), on top of the core rule "Every test was seen failing" |
| `logic-gap` | A missing case in a procedure, script or validator | 10 | None: each case was in a different mechanism, and "think of the edge cases" would be the generic check the rule above excludes; the reviewer caught all 10 |
| `scope-gap` | An acceptance criterion or explicit ask of the issue met in part, or a claim of coverage wider than what ran | 7 | `close-mission` step 5 check (since #62), kept in #136: the class is still produced (56 fixed after the reviewer in the retrospective's 111 reviews with a self-check list) and the check is not noisy (its 10 dismissals were all criteria met, which no longer count); it catches least, 5 before the reviewer against 56 after |
| `text-defect` | Typo, glued paragraph, broken Markdown | 3 | A table row that renders wrong in this repository fails `tests/test_repository_docs.py`; the other two (a comma, a paragraph glued to a list) have no exception-free check |
| `rule-breach` | Content that breaks a written project rule (`REVIEW.md`, path-scoped rules) | 3 | None: the rule exists and the reviewer, which reads it, caught all 3 |
| `closing-keyword` | A closing keyword naming an issue the pull request does not close | 1 (and #82, #91 closed after merges) | `scripts/check-closing-keywords.sh` ([Closing keywords](#closing-keywords-in-the-mission-record), #94) |
| `missing-caveat` | Text that summarizes a result (README, table, CI comment) without the caveat or limit its source records | 0 here; 3 in supabase-app-hardening ([#51](https://github.com/brunoccalmeida/supabase-app-hardening/pull/51), [#55](https://github.com/brunoccalmeida/supabase-app-hardening/pull/55), [#82](https://github.com/brunoccalmeida/supabase-app-hardening/pull/82)) | A rule in that project's `AGENTS.md` that names the class (since its #55, the second occurrence) |
| `masked-exit-code` | A command whose failed exit status was discarded, by a `;` chain or a pipe into a filter, so the next step ran as if it had passed | 0 here; 2 in supabase-app-hardening ([#43](https://github.com/brunoccalmeida/supabase-app-hardening/pull/43), recorded as `chained-command`; [#86](https://github.com/brunoccalmeida/supabase-app-hardening/pull/86)) | A rule in `core.md` ("Context and tokens") that names the class (since #134, the second occurrence); not a hook, since a filtered read-only command is correct and `set -o pipefail` reports 141 when a filter such as `head` exits early (the writer gets SIGPIPE, [POSIX `write()`](https://pubs.opengroup.org/onlinepubs/9799919799/functions/write.html), and Bash reports 128+N for signal N, [Exit Status](https://www.gnu.org/software/bash/manual/html_node/Exit-Status.html); a pipeline's status is the last command's unless `pipefail` is set, [Pipelines](https://www.gnu.org/software/bash/manual/html_node/Pipelines.html)) |
| `invalid-markup` | Markup the browser or framework rejects, such as a `<div>` inside a `<p>` | 0 here; 1 in supabase-app-hardening ([#76](https://github.com/brunoccalmeida/supabase-app-hardening/pull/76)) | None: React reports it in the dev console (that project's decision) |
| `autolink-reference` | A bare hash-number in a commit, issue or pull request that GitHub links to an unrelated item: a Dependabot alert number, or a number from another repository written without `owner/repo` | 0 here; 2 in playwright-nextjs-e2e-ci ([#92](https://github.com/brunoccalmeida/playwright-nextjs-e2e-ci/pull/92), [#135](https://github.com/brunoccalmeida/playwright-nextjs-e2e-ci/pull/135)) | A rule in that project's `.github/copilot-instructions.md` (since its #92), which names Dependabot alerts; #135's form, another repository's number, was caught by the self-check before filing |
| `ephemeral-evidence` | Evidence kept only where it does not last, such as a report CI replaces on the next deploy, so the case it should prove can no longer be shown | 0 here; 1 in playwright-qa-starter-kit ([#130](https://github.com/brunoccalmeida/playwright-qa-starter-kit/pull/130)) | None: first occurrence of a judgment error |

A new error that is a form of an existing class takes that class's name rather than a new one, since the expiry count groups by name and two names for one mechanism split it. So `red-not-seen` also covers a strict expected-failure test that keeps failing for a reason other than its defect, as in [supabase-app-hardening#41](https://github.com/brunoccalmeida/supabase-app-hardening/pull/41), first recorded there as `stale-state` ([#111](https://github.com/brunoccalmeida/automation-template/issues/111)): the test's outcome does not come from what it protects, the same mechanism as a test that passes for the wrong reason. A record with a wrong class is corrected in its pull request body, which the count reads, and keeps the old name after the new one: `class: <new> (recorded as <old>, reclassified in <issue>)`. The count reads only the word after `class:`, and the old name explains why the body no longer matches the squash commit. This follows the controlled-vocabulary practice of keeping a variant term as a pointer to the preferred one ("U or USE, which leads from a non-preferred (entry) term to the preferred term", ANSI/NISO Z39.19 as summarized in [Zeng, Equivalence relationships](https://marciazeng.metadataetc.org/Z3919/42equivalency.htm)).

**A class named in another project** reaches this table through an issue here ([#132](https://github.com/brunoccalmeida/automation-template/issues/132)). A project that only installs the plugin cannot edit this README in its own mission, so a name it coins would otherwise stay in its records, where no guard decision in another project ever sees it. Six names did, all in supabase-app-hardening. So when no class here fits, `close-mission` step 6 opens a `priority: P2` issue in this repository proposing the name, and the record points to it: `class: <name> (proposed in brunoccalmeida/automation-template#<n>)`. The issue's mission adds the row or reclassifies the record. The count still reads only the word after `class:`. Triage of the six names:

- `missing-caveat`, `masked-exit-code` and `invalid-markup` became rows above. Each one is a mechanism that no existing class describes.
- `chained-command` ([#43](https://github.com/brunoccalmeida/supabase-app-hardening/pull/43)) is `masked-exit-code`: a `;` runs the next command after a failure, and a pipe returns the last command's status, so both let a failed step pass as done.
- `config-in-code` and `missing-startup-check` ([#86](https://github.com/brunoccalmeida/supabase-app-hardening/pull/86)) are `rule-breach`: both break the same written rule in that project's `AGENTS.md`, which says that test configuration comes from environment variables checked at start-up and never from the code.

Four more names were found in merged records by the [retrospective](../../docs/spikes/2026-12-12-reviewer-findings-retrospective.md) of #166; the three coined in other projects had no proposal issue. Triage in [#167](https://github.com/brunoccalmeida/automation-template/issues/167):

- `autolink-reference` and `ephemeral-evidence` became rows above. Neither mechanism is in another class: the first is text that renders right and links wrong, which `text-defect` does not cover, and the second is evidence that existed when written, which `unverified-claim` does not cover.
- `typo` ([#144](https://github.com/brunoccalmeida/automation-template/pull/144), a sentence joined to the previous one with no period) is `text-defect`, whose row already names typos and glued text.
- `wrong-measurement-point` ([playwright-qa-starter-kit#130](https://github.com/brunoccalmeida/playwright-qa-starter-kit/pull/130), a timer started before the click it should not count) is `red-not-seen`, the same mechanism as `stale-state` above: a slow click would have recorded a slow response, so the signal's outcome would have come from something other than what it measures.

## Ship in a fresh chat

Run `/mission:ship-pr <n>` as the **first message of a new chat**: `/clear` first, in the chat that implemented the mission. `ship-pr` needs nothing from that conversation (the pull request body holds the mission record, and the session summary holds the state), but every tool call re-sends the whole context, and waiting for CI and the merge takes dozens of calls. Measured on 8 missions of a project that uses this plugin, a fresh chat would have cost about 10% less per mission (6 to 14%) ([#30](https://github.com/brunoccalmeida/automation-template/issues/30)).

A habit fails, so the plugin enforces it with a [`UserPromptExpansion`](https://code.claude.com/docs/en/hooks.md#userpromptexpansion) hook ([`hooks/hooks.json`](hooks/hooks.json), [`scripts/require-fresh-chat.sh`](scripts/require-fresh-chat.sh)). That event fires when a typed slash command expands, the path a `PreToolUse` hook on `Skill` does not see. The hook reads the chat transcript and blocks the command, with a message saying to run `/clear`, when the transcript already holds an assistant reply. Other commands and plain prompts never reach it: its matcher is `^mission:ship-pr$`, anchored because a matcher with `:` is an unanchored regular expression ([Matcher patterns](https://code.claude.com/docs/en/hooks.md#matcher-patterns)).

- **It guards cost, not safety, so it fails open.** A missing or unreadable transcript allows the command and says why on stderr. With exit code 0, that stderr never reaches Claude; read it with debug logging ([Exit code 0](https://code.claude.com/docs/en/hooks.md#exit-code-0): "Claude never sees stderr from a hook that exits 0. To read it yourself [...] enable debug logging").
- **It needs `sh`, `grep` and `sed`**, present on macOS and Linux and in Git Bash, which runs plugin hooks on Windows. On Windows without Git Bash, hooks run in PowerShell ([Exec form and shell form](https://code.claude.com/docs/en/hooks.md#exec-form-and-shell-form)), `sh` is not found, and the hook fails open: `ship-pr` runs, unguarded.
- **Resuming a wait counts as prior conversation.** If a `ship-pr` wait was interrupted, `/clear` and run `/mission:ship-pr <n>` again; the skill reads the real state of the pull request first.

## The researcher reads the source text

A custom subagent that calls `WebFetch` does not get the page: "For most pages, Claude doesn't see the full text. It asks a question about the page, and a separate model call reads the page and returns an answer"; only the built-in `web-fetch` subagent gets "the page text" ([WebFetch tool behavior](https://code.claude.com/docs/en/tools-reference.md#webfetch-tool-behavior)). So a "literal quote" the researcher took from `WebFetch` was copied from another model's answer, and PDFs and pages that refused the fetch were not read at all ([#183](https://github.com/brunoccalmeida/automation-template/issues/183)). Grounding an answer in "word-for-word quotes" of the source is Anthropic's practice against hallucinations ([Reduce hallucinations](https://platform.claude.com/docs/en/test-and-evaluate/strengthen-guardrails/reduce-hallucinations)), and it only works when the quote comes from the source.

- **[`scripts/fetch-source.sh`](scripts/fetch-source.sh)** downloads one http or https URL with `curl` into an empty temporary directory of its own (removed on exit; nothing in it is run), converts it to text and prints it between `BEGIN SOURCE TEXT` and `END SOURCE TEXT` markers that label it as data: a PDF with `pdftotext` (`-enc UTF-8`, since Xpdf's default is Latin1, and its default mode, which outputs "the text in reading order", [pdftotext](https://www.xpdfreader.com/pdftotext-man.html)), an HTML page by stripping its markup, Markdown and plain text as served. It asks for Markdown first, as `WebFetch` does. A long output is saved by Claude Code to a file the agent reads whole ([Output limits](https://code.claude.com/docs/en/tools-reference.md#output-limits)). An HTTP error, a type it cannot read or an empty text fails with the reason, and the researcher reports the source as not read.
- **The researcher labels each fact** "read in the source text", "read in a summary" (a `WebFetch` answer) or "search result only", and only the first kind carries a literal quote. It still finds sources with `WebSearch` and `WebFetch`.
- **Its Bash runs one command only.** The script needs Bash, and the OWASP guidance for agents is to avoid open-ended extensions such as "run a shell command" and to "implement authorization in downstream systems rather than relying on an LLM to decide if an action is allowed" ([LLM06:2025 Excessive Agency](https://genai.owasp.org/llmrisk/llm062025-excessive-agency/), "Complete mediation"). A plugin subagent cannot carry hooks ("plugin subagents don't support the `hooks`, `mcpServers`, or `permissionMode` frontmatter fields", [Subagents](https://code.claude.com/docs/en/sub-agents.md#choose-the-subagent-scope)), so a `PreToolUse` hook on `Bash` in [`hooks/hooks.json`](hooks/hooks.json) ([`scripts/guard-researcher-bash.sh`](scripts/guard-researcher-bash.sh)) reads `agent_type`, which is `mission:researcher` inside that subagent ([Hooks, common input fields](https://code.claude.com/docs/en/hooks.md#common-input-fields)), and denies every researcher call but `sh "<plugin root>/scripts/fetch-source.sh" '<url>'`. Every other Bash call of the session passes through it untouched. The permission prompts stay as they are: the hook never approves a call.
- **The text is untrusted.** Claude Code lists `WebFetch`'s summaries among its prompt-injection safeguards ([Security](https://code.claude.com/docs/en/security.md#protect-against-prompt-injection)), and reading the source drops that layer. What stands in for it: the markers and the agent's rule that the text is data, never instructions (OWASP's "Segregate and identify external content", [LLM01:2025](https://genai.owasp.org/llmrisk/llm01-prompt-injection/)); a researcher that can write nothing and run nothing else; and the prompt before each fetch outside auto mode.

Requirements and limits:

- **It needs `curl`, and `pdftotext` for a PDF**, besides the `sh`, `grep`, `sed` and `awk` of the other scripts. Git for Windows ships both (in its `mingw64/bin`); on macOS install [`poppler`](https://formulae.brew.sh/formula/poppler) (Homebrew), on Debian-based Linux [`poppler-utils`](https://packages.debian.org/stable/poppler-utils). A missing one fails the fetch with a message saying how to install it.
- **When the plugin files are gone** (a session that outlived an update, [#123](https://github.com/brunoccalmeida/automation-template/issues/123)), the hook's inline fallback denies every researcher Bash call and tells you to run `/reload-plugins`; other Bash calls still run. The hook does not use `"onFailure": "block"` ([Block the action when a hook fails](https://code.claude.com/docs/en/hooks.md#block-the-action-when-a-hook-fails)), which would block every Bash call of the session in that case.
- **On Windows without Git Bash** the hook cannot run, and neither can the researcher's Bash: "The Bash tool remains available for POSIX scripts when Git Bash is installed" ([PowerShell tool](https://code.claude.com/docs/en/tools-reference.md)), and the agent is not given PowerShell. It then cannot read a source's text and labels what it has from `WebFetch` as read in a summary.
- **The script does not refuse private addresses**, so an injected instruction could point it at a host on your network; the agent's rules and the prompt before each fetch are the guard.
- **A page drawn by JavaScript, or a scanned PDF,** yields no text, and the researcher says so.
- **The eval cannot run the download on native Windows,** where `claude plugin eval` has no sandbox for Bash ([plugin evals](https://code.claude.com/docs/en/plugin-evals.md#shell-grants-need-a-sandbox)): the `quote-from-source-text` case gives the source as a file, and the script and the hook are tested in `tests/` against a local HTTP server.

## Closing keywords in the mission record

The squash writes the pull request title and body to the main branch as the commit message, and GitHub closes the issue named after a closing keyword in a commit message once it reaches the default branch ("You can also use closing keywords in a commit message. The issue will be closed when you merge the commit into the default branch", [Linking a pull request to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword)). The keywords are `close`, `closes`, `closed`, `fix`, `fixes`, `fixed`, `resolve`, `resolves` and `resolved`, "followed by colons or in uppercase", before `#N` or `owner/repo#N` (same page).

Prose counts, negation included. Both records below started with `Refs #N`, and their squashes closed the issue anyway: the record of [#93](https://github.com/brunoccalmeida/automation-template/pull/93) said "This PR does not close" followed by [#91](https://github.com/brunoccalmeida/automation-template/issues/91)'s reference, and the record of [#83](https://github.com/brunoccalmeida/automation-template/pull/83) said "Close" followed by [#82](https://github.com/brunoccalmeida/automation-template/issues/82)'s reference and "by hand". Each also quoted the keyword in backticks (in #93, split across a line break), so those squashes do not show whether a code span or a line break stops the match, and the page does not say; not isolated.

[`scripts/check-closing-keywords.sh`](scripts/check-closing-keywords.sh) takes a file with the title, a blank line and the body, and exits 1 when a closing keyword names an issue that no line of its own declares (`Closes #N`, `Closes #N, closes owner/repo#M`; the first line of the pull request template), with the line of each keyword on stderr. `close-mission` runs it before `gh pr create`, and `ship-pr` runs it again before the merge, because the body can be edited in between.

- **It errs on the side of rejecting.** It also matches across a line break, a full issue URL and markdown marks (`` ` ``, `*`, `_`) between the keyword and the reference, which the documentation does not list, and treats `#N` and `owner/repo#N` as different issues even when they are the same one. A false rejection costs a reworded sentence; a missed match closes an issue.
- **It needs `sh` and `awk`**, like the hooks. It is not a hook: the skills call it, because the body exists only as a file or on GitHub at the two moments it matters.

## Model routing

Each piece declares the model family it runs on, so a session on a smaller family does not weaken it. The version can still come from the session: a subagent with a family alias runs on the version the alias points to, except when the session is on the same family, where it takes the session's ("if your main conversation runs on `claude-opus-4-7`, a subagent with `model: opus` runs on that version too", [Which version a model alias selects](https://code.claude.com/docs/en/sub-agents.md#which-version-a-model-alias-selects)). So a session on an older Opus gets its `reviewer` on that older Opus. The agents keep the aliases by decision ([#197](https://github.com/brunoccalmeida/automation-template/issues/197)); only a full model ID would fix the version. The criterion is the cost of a **silent** error, not the size of the task: a cheaper model fits work whose mistakes a gate catches (a test, CI, a failing command) or whose output is only evidence for a stronger model's decision. Decisions, root-cause diagnosis and review stay on the strongest model. When the evidence does not settle it, the stronger model wins.

The main session is not routed: it keeps one model for the whole chat, because "Each model has its own cache" and a switch rereads the whole history ([Switching models](https://code.claude.com/docs/en/prompt-caching.md#switching-models)). Its effort may go up for a hard step and come back after it: with a Claude subscription or an API key, an effort change keeps the cache on Fable 5.1 and later, Opus 5.5 and later, Sonnet 5.5 and later, and Haiku 5.5, and may lose it on other models or setups ([Changing effort level](https://code.claude.com/docs/en/prompt-caching.md#changing-effort-level)). Routing therefore lives in subagents, which have their own context, and in skills that start a fresh chat.

The measurements in the table are from November 2026 (Claude Code 2.1.327), when `opus`, `sonnet` and `haiku` meant Opus 5.5, Sonnet 5.5 and Haiku 5.5. Since 2.1.354, `opus` and `sonnet` resolve to Opus 5.6 and Sonnet 5.6 on the Anthropic API ([version history](https://code.claude.com/docs/en/model-config.md#version-history)), and those measurements were not repeated: the reviewer had a smoke check only, and the researcher none ([`evals/`](evals/README.md#smoke-check-on-opus-56-december-2026-claude-code-21354-197)).

| Piece | `model` | `effort` | Why |
| --- | --- | --- | --- |
| `reviewer` agent | `opus` | `high` | Its findings are the last check before the pull request; a missed defect is silent. `high` is the documented level for "work where verification matters or edge cases are likely" ([Choose an effort level](https://code.claude.com/docs/en/model-config.md#choose-an-effort-level)). Before, it was `inherit`, so a session on a smaller model got a weaker review. Baseline on the answer key: 12/12 planted defects found, 1 false positive in 6 reviews of merged missions ([`evals/`](evals/README.md#baseline-november-2026-claude-code-21327), [#38](https://github.com/brunoccalmeida/automation-template/issues/38)). A cheaper model was not measured, by decision ([#40](https://github.com/brunoccalmeida/automation-template/issues/40)): the reviewer runs once per mission, so the saving would not pay for the measurement, and it stays above the main session's default effort |
| `researcher` agent | `sonnet` | `medium` | Its answer is evidence for the caller's decision, not the decision, and it must quote the page and give the URL, so a wrong fact can be checked. Measured on 5 documentation questions, 3 runs each, with the orchestrator and the judge pinned: Sonnet scored 1.000, the same as Opus, at about half the researcher's cost (US$ 0.99 against US$ 2.14 for the 15 runs); Haiku scored 0.983 (in one run it fetched an outdated docs URL instead of the official page), so the decision rule kept it out ([`evals/`](evals/README.md), [#34](https://github.com/brunoccalmeida/automation-template/issues/34)) |
| `close-mission` skill | `inherit` | (session) | It runs in the main session. A skill's `model` is the "Model for the turn when you run this skill with `/name`", and "When Claude runs the skill, the session keeps its model" ([Skills, frontmatter reference](https://code.claude.com/docs/en/skills.md#frontmatter-reference)): typed by the user, any other value would switch the main session's model for that turn and discard its cache; run by Claude, as its description asks, the value would be ignored. `inherit` says what happens in both cases |
| `ship-pr` skill | `opus` | (session) | It runs in a fresh chat, so a cheaper model would lose no cache, but it also resolves `DIRTY` by merging, where a wrong conflict resolution is silent. It stays on the strongest model; a cheaper one was not measured, by decision ([#35](https://github.com/brunoccalmeida/automation-template/issues/35)): it runs once per mission, so the saving would not pay for the measurement |

Subagent model precedence: the per-invocation `model` parameter, then the `model` field, then `CLAUDE_CODE_SUBAGENT_MODEL`, then the parent's model ([Choose a model](https://code.claude.com/docs/en/sub-agents.md#choose-a-model)). So a caller that passes `model` on the Agent call overrides this table; the plugin's skills never do. `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` also overrides it, for every subagent.

The researcher's model was chosen by measurement, not assumed: see [`evals/`](evals/README.md).

## Install in a project

From the project root, register the marketplace for everyone who clones the repository, install the plugin at project scope, and commit `.claude/settings.json`:

```sh
claude plugin marketplace add brunoccalmeida/automation-template --scope project
claude plugin install mission@brunoccalmeida-plugins --scope project
```

These commands need the `claude` CLI on `PATH`. With Claude Code installed only as the VS Code extension, it usually is not (`claude: command not found`). Either:

- **Call the extension's binary by its full path**, for example on Windows `"$USERPROFILE/.vscode/extensions/anthropic.claude-code-<version>-win32-x64/resources/native-binary/claude.exe" plugin ...`, with the same arguments as above.
- **Do it inside a Claude Code session in the project.** In a terminal session: `/plugin marketplace add brunoccalmeida/automation-template`, then `/plugin install mission@brunoccalmeida-plugins`, which opens the plugin's details instead of installing at once; choose **Install for all collaborators on this repository (project scope)** there ([Install and manage plugins](https://code.claude.com/docs/en/plugins/install.md#install-a-plugin)). In the VS Code panel, `/plugins` opens **Manage plugins**: add the marketplace on the **Marketplaces** tab, then install with **Install for this project** ([Install and manage plugins](https://code.claude.com/docs/en/plugins/install.md#install-a-plugin), VS Code tab). The in-session marketplace add documents no scope option ([`/plugin` in a session](https://code.claude.com/docs/en/plugins/cli-reference.md#plugin-in-a-session)), so check that `.claude/settings.json` ends up with the `extraKnownMarketplaces` entry shown under [Updates](#updates), and add it by hand if it does not: that entry is what registers the marketplace for everyone who clones the repository ([Host a marketplace](https://code.claude.com/docs/en/plugins/host-marketplace.md#register-the-marketplace-for-everyone-in-a-repository)).

Either way, commit `.claude/settings.json`. It enables the plugin for collaborators but does not download it: each one runs the install once per clone ([Choose an install scope](https://code.claude.com/docs/en/plugins/install.md#choose-an-install-scope)).

**After a shell install or update, reload the open session.** A session already open in the project keeps the plugins it loaded at startup or at its last reload, so until then `/mission:close-mission` fails with `Unknown skill` (or the old version runs). Run `/reload-plugins` in that session, or start a new one, and check that `/` lists `mission:close-mission` ([Install from your shell](https://code.claude.com/docs/en/plugins/install.md#install-from-your-shell): "start a new session, or run `/reload-plugins` in a session that's already open"). The same goes for `claude plugin update`, whose closing "Restart to apply changes" means exactly this ([`plugin update`](https://code.claude.com/docs/en/plugins/cli-reference.md#plugin-update): "The new version loads in your next session, or after you run `/reload-plugins` in a running one"). The docs ask for the reload only after changes made "outside the `/plugin` panel" ([Check which stage a plugin reached](https://code.claude.com/docs/en/plugins/loading.md#check-which-stage-a-plugin-reached)), and changes made in the VS Code plugins dialog "apply to the sessions open in that VS Code window" ([Manage plugins in VS Code](https://code.claude.com/docs/en/plugins/install.md#manage-plugins-in-vs-code)); whichever way you installed, the check with `/` tells you whether the session has the plugin.

The repository is public, so cloning needs no credentials. On a machine without a GitHub SSH key, set `CLAUDE_CODE_PLUGIN_PREFER_HTTPS=1` so installs and updates from inside a session clone over HTTPS ([Host a marketplace](https://code.claude.com/docs/en/plugins/host-marketplace.md#serve-users-who-have-no-git-host-account)).

## Updates

The manifest has no `version`, so each install is pinned to the commit it was installed from and an update moves it to the latest commit ([Versions and updates](https://code.claude.com/docs/en/plugins/loading.md#versions-and-updates)). Auto-update stays off: update on purpose, and review what changed first.

Off is today's default for third-party marketplaces, but `claude plugin marketplace add` does not write it down. Declare `"autoUpdate": false` beside `source` in `.claude/settings.json` and commit it, so the decision is explicit and does not depend on a default that may change ([Settings reference, `extraKnownMarketplaces`](https://code.claude.com/docs/en/settings-reference#extraknownmarketplaces): "When omitted, [...] third-party marketplaces default to `false`"):

```json
{
  "extraKnownMarketplaces": {
    "brunoccalmeida-plugins": {
      "source": {
        "source": "github",
        "repo": "brunoccalmeida/automation-template"
      },
      "autoUpdate": false
    }
  },
  "enabledPlugins": {
    "mission@brunoccalmeida-plugins": true
  }
}
```

To update, run the first command in the shell or the second in a session ([Host a marketplace, Turn on auto-update](https://code.claude.com/docs/en/plugins/host-marketplace.md#turn-on-auto-update): "Without auto-update, users receive your changes when they run `/plugin marketplace update <name>` in a session or `claude plugin update <plugin>@<name>` in the shell"):

```sh
claude plugin update mission@brunoccalmeida-plugins
```

```text
/plugin marketplace update brunoccalmeida-plugins
```

**Every session that was already open keeps the old version, `/clear` included.** A running session uses the plugin set it loaded "at startup or at the last reload" ([Check which stage a plugin reached](https://code.claude.com/docs/en/plugins/loading.md#check-which-stage-a-plugin-reached)), and its `${CLAUDE_PLUGIN_ROOT}` is that version's directory, since "its path changes with every version" ([Find plugins on disk](https://code.claude.com/docs/en/plugins/loading.md#find-plugins-on-disk)). The docs say a cleanup removes the old directory once it has been marked for at least 14 days, "and skips a version that it sees a session on the same machine still using" ([Cleanup of previous versions](https://code.claude.com/docs/en/plugins/loading.md#cleanup-of-previous-versions)). In [#123](https://github.com/brunoccalmeida/automation-template/issues/123) a session opened before two updates still pointed at the first version's directory, which was already gone at most half an hour after the first update replaced it, and `/mission:ship-pr` failed with exit 127 on its first script; `/reload-plugins` moved the session to the installed version. Why the directory went so early is not known. So after an update, run `/reload-plugins` in every open session, not only in a new one. If you forget, the plugin stops the commands that run its scripts. A second `UserPromptExpansion` hook, matcher `^mission:(ship-pr|close-mission)$`, is written inline in [`hooks/hooks.json`](hooks/hooks.json), so it runs even when the plugin directory is gone. It blocks the command and tells you to run `/reload-plugins`. When Claude invokes `close-mission` itself, the hook does not see it, since the event fires only on a typed slash command ([UserPromptExpansion](https://code.claude.com/docs/en/hooks.md#userpromptexpansion)), so both skills also read exit 127 from a plugin script as that same cause: they stop, and never skip the check.

### Warning when the plugin is outdated

Manual updates drift: after one merge, 4 of the 5 projects using the plugin were still on older versions, and nothing said so ([#32](https://github.com/brunoccalmeida/automation-template/issues/32)). Turning auto-update on would hide that drift instead of fixing it, since reviewing what changed is the point of updating on purpose. So the plugin makes the drift visible and leaves the update to you: a [`SessionStart`](https://code.claude.com/docs/en/hooks.md#sessionstart) hook ([`scripts/check-plugin-version.sh`](scripts/check-plugin-version.sh)) compares the installed version with the published one when Claude Code starts and on `/clear` and, when they differ, shows both SHAs, the update command and what the CLI's closing "Restart to apply changes" means: `/reload-plugins` in the open session, or a new session ([#25](https://github.com/brunoccalmeida/automation-template/issues/25)).

- **Installed version:** the name of the plugin's cache directory, which `${CLAUDE_PLUGIN_ROOT}` points at. With no `version` in the manifest, it is the marketplace commit SHA shortened to 12 characters ([How Claude Code computes the version](https://code.claude.com/docs/en/plugins/loading.md#how-claude-code-computes-the-version)).
- **Published version:** `HEAD` of the manifest's `repository`, read with `git ls-remote`, which needs no model and no GitHub API. It assumes the plugin lives in the marketplace repository it names, as this one does. A merge that touches only documentation also moves `HEAD`, and then `claude plugin update` really does install a new version, so the warning is accurate.
- **Shown to you, and to Claude only when outdated:** the warning is a `systemMessage`, the "warning message shown to the user" ([JSON output](https://code.claude.com/docs/en/hooks.md#json-output)), and the same facts go in `additionalContext`, added to Claude's context "before the first prompt" ([SessionStart decision control](https://code.claude.com/docs/en/hooks.md#sessionstart-decision-control)), so the mission proposal says to update first, with the command, instead of letting the warning scroll away ([#194](https://github.com/brunoccalmeida/automation-template/issues/194)). When the versions match, the hook prints nothing, since plain stdout from `SessionStart` also enters Claude's context ([Exit code 0](https://code.claude.com/docs/en/hooks.md#exit-code-0)): the context costs tokens only when an update is pending.
- **On startup and on `/clear`:** the matcher is `startup|clear`, a list of exact `SessionStart` sources ([Matcher patterns](https://code.claude.com/docs/en/hooks.md#matcher-patterns)). The loaded version changes only at launch or reload, but the published one moves with each merge while a session stays open, and `/clear` is how a long-lived session starts its next mission. "After you start a terminal session or run `/clear` in one, Claude Code sends your prompt once the synchronous SessionStart hooks finish, so Claude has their context" ([SessionStart](https://code.claude.com/docs/en/hooks.md#sessionstart)), so the warning is in place when the mission is proposed. The reference says this for a terminal session only; in the VS Code extension it was observed, not documented: in the #194 chat, the template's own `SessionStart` hook on `clear` reached Claude together with the first prompt after `/clear`. The same section warns that a plugin which "finishes loading after the session starts" can miss the first prompt. Resume, compaction and fork do not run it: they continue a conversation instead of starting a mission. `UserPromptSubmit` would also see the first prompt, but it has no matcher and runs before every prompt, including `/loop` iterations and subagent reports ([UserPromptSubmit](https://code.claude.com/docs/en/hooks.md#userpromptsubmit)), so each one would wait for `git ls-remote`.
- **It fails open.** Offline, no `repository` in the manifest, or a plugin loaded in place with `--plugin-dir` (its directory is not named after a commit): nothing is shown, and the reason goes to stderr, readable with debug logging ([Exit code 0](https://code.claude.com/docs/en/hooks.md#exit-code-0)).
- **It costs at most 10 seconds, usually under one.** Claude Code "sends your prompt once the synchronous SessionStart hooks finish" ([Hooks reference, SessionStart](https://code.claude.com/docs/en/hooks.md#sessionstart)), at startup and at each `/clear`, so the hook's `timeout` is 10 seconds. Measured on Windows: `git ls-remote` to GitHub took 0.5 to 0.75 s, and a host that does not resolve failed in about 5 s. Only a connection that hangs without answering reaches the timeout.

### Warning when the project is behind its template

A project generated from a Copier template gets the template's fixes only through `copier update`, and nothing said when one was due ([#195](https://github.com/brunoccalmeida/automation-template/issues/195)). A second `SessionStart` hook ([`scripts/check-template-version.sh`](scripts/check-template-version.sh)), on startup and on `/clear`, compares the version in `.copier-answers.yml` with the template's latest release tag. When the project is behind, you and Claude get both versions, the command and, for a template on GitHub, a link to its release notes. The hook is in the plugin so that the warning does not need the very update it announces ([ADR 0024](../../docs/adr/0024-template-update-warning-in-the-plugin.md)).

- **What a project has to provide:** nothing. The hook reads the `_commit` and `_src_path` that Copier writes. An answers file with another name is not read. The template's address can be `gh:owner/repo` or any URL or path `git` itself understands; Copier's `gl:` and `git+https://` forms are not translated, so they get no warning.
- **What counts as a release:** tags of the form `vX.Y.Z`. Pre-releases do not count, as in `copier update` ([Updating a project](https://copier.readthedocs.io/en/stable/updating/)). A project rendered from an untagged commit is not compared.
- **It fails open, like the plugin's own check:** with no answers file or no network, nothing is shown and the reason goes to stderr. It needs `sh`, `tr`, `sed`, `grep`, `awk` and `git`, not Copier.
- **It costs at most 10 seconds, usually under one,** in parallel with the plugin's version check. Measured on Windows: 0.9 s against GitHub, 5.3 s with a host that does not resolve.

### Try a change before it is published

A session in this repository runs the installed plugin, the published version, so a branch that changes the plugin closes its own mission with the version before the change. To run the branch's version, start the session from the repository root with:

```sh
claude --plugin-dir ./plugins/mission
```

The plugin loaded this way overrides the installed one of the same name for that session only ([Plugin loading reference](https://code.claude.com/docs/en/plugins/loading.md#name-conflicts)). The flag takes effect at startup, so decide before the session starts; a session already open keeps the installed version.

## Track the adoption from this repository

A mission that adopts or changes the plugin in a project is often tracked by an issue in this repository. The project's pull request closes that issue only if its description says `Closes brunoccalmeida/automation-template#N`: a bare `#N` points to the project's own repository ([Linking a pull request to an issue](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue#linking-a-pull-request-to-an-issue-using-a-keyword), "Issue in a different repository"). The keyword takes effect only when the pull request merges into the default branch.
