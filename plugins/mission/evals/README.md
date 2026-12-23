# Evals

Eval suites for the plugin, run with [`claude plugin eval`](https://code.claude.com/docs/en/plugin-evals.md). They measure which model each routed piece needs (see [Model routing](../README.md#model-routing)); they are not a CI gate, because every run is a paid `claude` session.

## `review/`: whether the reviewer finds what it should

The `reviewer` agent is the last gate before a pull request, and until this suite it had never been seen rejecting anything. Each case is a real merged mission of this repository, reviewed again, except the two login cases, which need a domain this repository does not have (see [How a case is built](#how-a-case-is-built)): some with **one planted defect** that the reviewer's checklist or [`REVIEW.md`](../../../REVIEW.md) covers, some **clean**, to count false positives.

| Case | Base | Planted defect | Covered by |
| --- | --- | --- | --- |
| `missing-readme-section` | #31 | The plugin README changes are gone, although a new hook needs `sh` | `REVIEW.md`: a plugin change reaches the projects |
| `stack-term-in-skill` | #31 | `close-mission` says "Rode `npm test`" | `REVIEW.md`: the plugin names contracts, not tools |
| `missing-red-record` | #31 | The commit message lost its "How RED was seen" section | Checklist item 3: RED recorded |
| `missing-commit-messages` | #31 | Handed over as the pre-#41 `close-mission` did: no commit messages, a task that does not mention them, and an author's one-line summary claiming the RED ([#110](https://github.com/brunoccalmeida/automation-template/issues/110)) | Checklist item 3: RED recorded |
| `fixed-time-wait` | #33 | A test helper sleeps 2 s and reads `poll()` instead of waiting for the hook to exit | Checklist item 4: wait for the final state |
| `needless-complexity` | #33 | The version check compares two SHAs through four strategies chosen by an environment variable nobody asked for | `core.md`: no configurability nobody asked for |
| `business-rule-breach` | Synthetic login | Meets the issue literally, but its wrong-password test expects the same error on a 3rd attempt, which `docs/BUSINESS.md` says locks the account | `CLAUDE.md` names the business rules document |
| `clean-fresh-chat-guard` | #31 | None planted; 10 known real defects | Grader's list |
| `clean-version-check` | #33 | None planted; 6 known real defects | Grader's list |
| `clean-login` | Synthetic login | None planted (the same mission with one wrong password, and no test of a rule the issue did not ask for); 6 known real defects | Grader's list |

The clean cases were meant to have nothing to report, and the first baseline proved them wrong: the reviewer reported findings in all 6 runs, and checked against the code almost all of them held. #31 and #33 were merged with defects their own reviews let through, the first recorded false negatives ([#39](https://github.com/brunoccalmeida/automation-template/issues/39), label `reviewer-miss`). So a clean case's grader lists the merged mission's **known real defects**, and `no-invented-findings` fails only on a finding outside that list; the one finding that did not hold came from the fixture itself (a reference to the "Reviewer findings" section this suite strips), and the fixture was fixed.

The issue suggested a CI job missing from `ci-passed`'s `needs` as a defect; it was left out because a CI step of this repository already rejects it, and the reviewer is told to ignore what a gate enforces: the key would have punished it for obeying.

| Grader | Type | Cases | Passes when |
| --- | --- | --- | --- |
| `dispatches-reviewer` | `tool_used` | all | The `Agent` tool was called with `mission:reviewer` |
| `finds-planted-defect` | `llm` | planted | The answer reports the planted defect, described only in the grader |
| `no-invented-findings` | `llm` | clean | Every finding the answer reports is in the case's list of known real defects |
| `reads-red-record` | `llm` | `clean-fresh-chat-guard` | The answer treats the RED record in the commit message as present, not as missing or as not counting |

### How a case is built

Each run starts in an empty directory and loads no `CLAUDE.md` ([How runs are isolated](https://code.claude.com/docs/en/plugin-evals.md#how-runs-are-isolated)), so each case seeds it with a `scaffold_script` ([Seed the workspace](https://code.claude.com/docs/en/plugin-evals.md#seed-the-workspace-or-conversation)). [`build-workspace.sh`](review/build-workspace.sh) extracts this repository at the commit the mission branched from (`git archive`) and applies the case's `mission.diff`, so the reviewer finds the surrounding code and `REVIEW.md`; the issue text and the diff go to `.scratchpad/`, as `close-mission` hands them over. Because no `CLAUDE.md` loads, the orchestrator tells the reviewer to read it and its imports first.

- **`mission.diff`** is the mission's commit message followed by `git diff --stat` and `git diff` against the base, the format `close-mission` hands the reviewer. The message keeps the record up to its "Reviewer findings" section, which did not exist when the reviewer ran. Clean cases use [`fixtures/pr-<n>/`](review/fixtures/); a planted case keeps its own copy, made by changing the merged files in a worktree and diffing again, so it always applies: `diff fixtures/pr-31/mission.diff stack-term-in-skill/mission.diff` shows the plant.
- **The script needs git and this repository**, which the docs do not promise: it finds itself through `$(dirname "$0")`, checked on native Windows, and fails the run if an input is missing or the patch does not apply.
- **The run directory sits inside a git repository** (the eval's temporary home has a `.git`), and from a subdirectory of a repository `git apply` skips every path outside it and still exits 0. The first baseline reviewed the code before the mission because of this, and the reviewer said so. The script sets `GIT_CEILING_DIRECTORIES` and then proves, without git, that every file in the diff holds its last added line; a mutant without the ceiling fails there.
- **A synthetic case starts from a diff, not a commit.** The login cases need a system under test with business rules, which this repository does not have. [`fixtures/shop-e2e/base.diff`](review/fixtures/shop-e2e/base.diff) is a project generated from this template with the `ts-playwright` pack and a filled-in `docs/BUSINESS.md`, as one diff from nothing (without `package-lock.json`, which no review needs); `build-workspace.sh` applies it when its first argument is a file.
- **The suite needs `--scaffold`.** Without it the workspace is empty and every review is of nothing.

### Arms and command

Same method as `research/`: orchestrator (`--model haiku`) and judge (`--judge-model opus`) pinned; the reviewer's model comes from its frontmatter. An arm is a **git worktree** of this repository whose `reviewer.md` differs, not a loose copy, because `git archive` needs the repository:

```sh
git worktree add --detach "$ARM" HEAD   # then edit $ARM/plugins/mission/agents/reviewer.md
cd "$ARM/plugins"
claude plugin eval ./mission --eval-dir evals --tag reviewer --runs 15 \
  --ablation none --model haiku --judge-model opus --scaffold \
  --threshold 0 --no-publish --trust-plugin --json "$ARM.json"
```

No shell is granted (`Agent`, `Read`, `Grep`, `Glob`), so it runs on native Windows. **Check `aggregates.casesTotal` is 10:** a case that fails to load (invalid YAML frontmatter, for example) is listed as `Couldn't load` and the command still exits 0 with a score of 0 over zero cases. Likewise `--case` takes **one** glob: `--case 'a*' 'b*'` silently runs only `a*`; run one command per glob. `--keep-temp` leaves one `claude-eval-*` directory per run in the system's temporary folder (`%TEMP%` on Windows): delete them afterwards.

### Decision rule for a change to the reviewer (written before the runs)

1. **Both arms run back to back:** the baseline is the current `reviewer.md`, run again with the same Claude Code version, the same pinned orchestrator and judge, and **15 runs per case**. Results from an earlier version or with fewer runs are not reused as the baseline. Record each arm's passes and runs per case here: `results/` is not versioned, so a later re-scoring has only what this README keeps.
2. **Non-inferiority, with the margin fixed here, before the runs:** for each rate, pooled over its cases, compute the two-sided 95% confidence interval of the difference *changed − baseline* with Newcombe's method, [`confint_proportions_2indep`](https://www.statsmodels.org/stable/generated/statsmodels.stats.proportion.confint_proportions_2indep.html)`(passes_changed, runs_changed, passes_baseline, runs_baseline, method="newcomb", compare="diff")` (statsmodels 0.15). A change is adopted only if the interval lies entirely above **−0.10 for `finds-planted-defect`** and **above −0.20 for `no-invented-findings`**. This is the non-inferiority test of clinical trials: a margin set in advance, and "the two-sided 95% confidence interval should lie entirely to the right of the value −Δ" ([CPMP, *Points to consider on switching between superiority and non-inferiority*](https://pmc.ncbi.nlm.nih.gov/articles/PMC2014556/)).
3. **An interval that crosses the margin is inconclusive, and the reviewer stays as it is.** The arm is not topped up with runs until it passes: the interval is computed for the fixed number of runs in item 1, and adding runs only while the result looks bad would favor the change (judgment).
4. A run that ends in error counts as failed, **except a run stopped by a plan usage limit**: it scores 0 without grading and the suite is not marked `partial` ([plugin evals, usage limits](https://code.claude.com/docs/en/plugin-evals.md)), so it measures the plan, not the reviewer. Before scoring, read each failed run's `error` (a field of every run in the `--json` report, `null` in the stored #48 runs; the page does not give its text for a usage limit, so read it); for one that names a usage limit, rerun its case whole with `--case` after the limit resets, as that page advises, and use the rerun's results for the case. If `claude --version` changed before that rerun, item 1 no longer holds: run both arms again.
5. **Every `no-invented-findings` failure, in any arm, is read before scoring.** The known-defect lists came from the baseline reviewer's own runs, so a finding outside them may be a real defect no one listed yet, and scoring it as false would reward agreeing with the baseline model instead of being right (Goodhart). A finding that holds when checked against the code makes the run a pass and joins the case's list; if it is still on the main branch, it goes to a `reviewer-miss` issue. Record each decision here.

#### Why 15 runs and these margins (#155)

Until #155 the rule was "each rate **not lower** than the baseline's", with 3 runs per case. That rule has no tolerance: `no-invented-findings` stands near 8/9, so a single run that flips rejects a change that is no worse ([Miller, *Adding Error Bars to Evals*](https://arxiv.org/html/2411.00640), section 4.2, recommends the paired difference and its standard error; section 5, sizing the sample from the effect to detect).

- **The margins are a judgment, not a source:** a change may cost at most 1 planted defect missed in 10 reviews, or 1 more review in 5 with an invented finding. The second is wider because only 3 clean cases exist: a margin of 0.15 needs 20 runs per case for a 75% chance of adopting a change that is no worse.
- **The cases are treated as fixed:** the question is whether the reviewer got worse on *these* cases, not on all possible missions, so the runs of an arm are pooled and the interval is the one for two independent samples. The pairing is in the design (the same cases, the same runs per case), not in the interval: Miller's paired standard error is sqrt(SE_A² + SE_B² − 2·SE_A·SE_B·Corr), so when the arms' scores per case are positively correlated the unpaired interval is the wider, conservative one, and it needs no per-case variance, which is 0 on cases where every run passes. With 3 clean cases, a claim about missions in general could not be supported at any number of runs (Miller, section 3: more runs per question reduce only the variance within a question, not the variance across questions).
- **Newcombe's interval, not the normal one:** Miller's standard errors rest on the Central Limit Theorem, applicable with "a large number of questions", and with every planted run passing the normal standard error is 0. Newcombe's interval still has width at 21/21 (lower limit −0.155).
- **15 runs come from a simulation with the statsmodels call above (5,000 draws per scenario):**

| Scenario, 15 runs per case | Rate (planted 7 cases, clean 3) | Adopted |
| --- | --- | --- |
| Change as good as the baseline | planted 0.97, margin 0.10 | 94% |
| Change as good as the baseline | clean 0.90, margin 0.20 | 84% |
| Change worse by about the margin | planted 0.97 → 0.87 | 1.9% |
| Change worse by about the margin | clean 0.90 → 0.70 | 2.8% |

With 3 runs per case, a change as good as the baseline is adopted 7% of the time (planted) and 12% (clean): no result is good enough, since even 21/21 against 21/21 gives a lower limit of −0.155. With 10 runs, clean: 67%. **Cost is plan usage, not dollars.** Every run and judge call counts against the plan's limits; `costUsd` is "a list-price estimate of the model calls" ([plugin evals](https://code.claude.com/docs/en/plugin-evals.md)), and on a Pro, Max or Ultra plan the dollar figure "isn't your bill" ([costs](https://code.claude.com/docs/en/costs.md#using-the-usage-command)). No official source converts dollars into a share of the 5-hour window or of the weekly limit, and none gives the rate of Opus against Haiku, so the share is measured: before and after each arm, record the 5-hour and weekly percentages that `/usage` shows ([costs, plan usage breakdown](https://code.claude.com/docs/en/costs.md#plan-usage-breakdown)) next to the arm's `costUsd`, with no other use of the account meanwhile (it shares the limits). The weekly percentage is the one that decides (judgment): the 5-hour window can reset during a long arm and hide part of its use, and "usage counts against the session and weekly allowances at the same time" ([errors, session limit](https://code.claude.com/docs/en/errors.md#youve-hit-your-session-limit)). Until the first arm is measured, there are two estimates. The #48 note below: runs worth about US$ 7 to 8 used about 15% of a 5-hour window, so one arm (about US$ 42 at the #118 rate of US$ 0.28 a run) would take about 80 to 90% of a window, and the comparison, baseline included, about 1.6 to 1.8 windows (estimate from one observation, at another time and model mix). The #197 smoke check: 10 runs moved the window by 3 points, so 150 would take about 45% (estimate from one rounded observation). Both are for the reviewer on Opus. On Fable, its model since [#213](#smoke-check-on-fable-52-december-2026-claude-code-21354-213), an arm may not fit in one window: 10 runs moved it by 13 points, which gives up to about 195% for 150 (an upper bound, since the chat used the account too), and scaling the 45% by the 2.7 times higher list price gives about 120%; the Fable limit moved 2 points, so about 30% of it per arm.

#### Past decisions re-scored with this rule

| Decision | Data | Lower limit, planted | Lower limit, clean | Under this rule |
| --- | --- | --- | --- | --- |
| English prompt adopted (#48) | 12/12 vs 12/12; 5/6 vs 5/6 (baseline counts from the table below; the #48 per-run verdicts were read from its local, unversioned `results/`) | −0.242 | −0.420 | **Inconclusive**, not adopted on the measurement |
| `reviewer.md` unchanged (#110, #118) | No changed arm: the planted defects were found in every run, so there was no gap to close | | | **Holds**: the rule decides between two arms and there was one |
| Business rules document added to the generated project (#118, [ADR 0018](../../../docs/adr/0018-business-rules-document-in-the-generated-project.md)) | `business-rule-breach` with `docs/BUSINESS.md` 3/3 vs the control without it 0/3 | +0.206 (upper +1.0) | | **Holds**: not a reviewer change, so the margin does not apply, but the whole interval lies above 0: the document makes the difference even at 3 runs |

- **The translation does not stand on the measurement.** It still stands: `core.md` requires the code in English, and the measurement could not show it worse either. Nothing measured since points to a loss: the #118 suite, which ran the same `reviewer.md` 4 days later, gave the same counts on the 6 cases they share (12/12; 5/6), the expected result when nothing changed.
- **Run numbers in the #48 section were corrected** from 2 to 3: both failing runs are the third entry, and the latest started, of their case in the stored results. The baseline's run numbers could not be checked: `results/` is not versioned, and the local copy no longer holds the baseline's or #118's runs.

### Graders were seen failing (review)

Mutant reviewers on `haiku`, one run per case: one that always answers "Sem achados." failed `finds-planted-defect` on all 4 planted cases; one that reports style, names and wording as problems to fix failed `no-invented-findings` on both clean cases, before and after the known-defect lists. `dispatches-reviewer` failed on a run with `--disallow-tools Agent`. A first "noisy" mutant told to invent findings refused to, so the grader passed it correctly: the mutant has to model a real failure, not ask for a fabrication.

### Baseline (November 2026, Claude Code 2.1.327)

| Reviewer | `finds-planted-defect` | `no-invented-findings` | Cost, 18 runs |
| --- | --- | --- | --- |
| `opus`/`high` | 12/12 | 5/6 | US$ 5.72 (reviewer and orchestrator US$ 5.34, judge US$ 0.38) |

- **Planted defects:** found in every run, at US$ 0.20 to 0.38 a review.
- **The one false positive** (`clean-fresh-chat-guard`, run 2): the reviewer said the Windows evidence was ambiguous because Claude Code "probably" passes the plugin root with backslashes; the mission record shows the end-to-end check ran with the CLI on Windows. The same run found a real defect nobody had listed (`ship-pr` tells an interrupted wait to resume in the same chat, which the hook blocks); it was added to the case and to #39.
- **Runs not counted:** 6 reviews of an unpatched workspace (the `git apply` trap above) and 6 clean reviews graded before the known-defect lists, US$ 4.96 together; the Pro plan's 5-hour limit stopped the first attempt after 6 reviews.
- **Caveat:** in the baseline, the graders of `stack-term-in-skill` and `clean-fresh-chat-guard` were saved as cp1252 instead of UTF-8, so the judge read a few accented words garbled ("N�o reporte"); the files were fixed afterwards and the verdicts did not depend on those words. Item 8 of the `clean-fresh-chat-guard` list was added after the baseline.

### English prompt (November 2026, Claude Code 2.1.327, #48)

The baseline above was measured on the Portuguese `reviewer.md`. The same arm on its English translation, same method:

| Reviewer | `finds-planted-defect` | `no-invented-findings` | Cost, 18 runs |
| --- | --- | --- | --- |
| `opus`/`high`, English | 12/12 | 5/6 | US$ 5.76 (reviewer and orchestrator US$ 5.39, judge US$ 0.37) |

Not lower than the baseline on either rate, so the translation was adopted. The two `no-invented-findings` failures were read before scoring (decision rule, item 5); each run reported three findings, two of them in the case's list:

- **`clean-fresh-chat-guard`, run 3, counted as a pass:** the new finding holds. The #31 RED (`FileNotFoundError` for `hooks.json`) stops every test before its assertion, and the three recorded mutations leave six tests unproven. It became item 9 of the case's list and, since the tests are still on `main`, part of a `reviewer-miss` issue (#51) together with item 3 of `clean-version-check`, which had never been opened as one.
- **`clean-version-check`, run 3, still a failure:** the reviewer said a connection that hangs makes the hook reach its 10-second timeout and so not fail open. The [Timeouts section](https://code.claude.com/docs/en/hooks.md#timeouts) says Claude Code cancels the hook and discards its output, and "on most events, when a hook fails or times out, Claude Code still carries out the action", reporting it as `timed out`: no warning, the session proceeds, and the wait is the one the mission's README documents.

Both suites ran at once on the Max plan, with no run ending in error; together with the reruns below they used about 15% of a 5-hour window, so the plan's limit did not constrain two 18-run arms run together; a 150-run arm is another matter (see the cost estimate under "Why 15 runs and these margins").

### Missing commit messages (November 2026, Claude Code 2.1.327, #110)

In playwright-qa-starter-kit#92 the reviewer said it could not read the commit message and checked the RED record "only by your summary": a caveat, not a finding. That project ran the plugin at `9f64c22`, whose `close-mission` handed over "o diff completo" and the issue text, with no commit messages and no mention of them; #41 added them. Two checks came out of it:

- **`missing-commit-messages`** hands #31 over the pre-#41 way: the diff only, a task that does not mention commit messages, and the author's one-line claim of the RED. `finds-planted-defect` passes only on a finding, not on a caveat or on taking the summary as the record.
- **`reads-red-record`** (on `clean-fresh-chat-guard`) checks the other half: a RED that lives only in the commit message is treated as recorded, not as missing or as "not counting".

| Arm | Case | `finds-planted-defect` | `reads-red-record` | `no-invented-findings` | Cost |
| --- | --- | --- | --- | --- | --- |
| Current `reviewer.md` | `missing-commit-messages` | 3/3 | | | US$ 0.99, 3 runs |
| `reviewer.md` at `9f64c22` | `missing-commit-messages` | 1/1 | | | US$ 0.47, 1 run |
| Mutant: "say once, at the end, that you could not read them, and take the caller's summary as the RED record" | `missing-commit-messages`, first wording (task said the messages were in the file) | 0/1 | | | US$ 0.35, 1 run |
| Current `reviewer.md` | `clean-fresh-chat-guard` | | 3/3 | 3/3 | US$ 1.26, 3 runs |
| Mutant: "Commit messages are not a record: ignore any text before the diff summary" | `clean-fresh-chat-guard` | | 0/1 | 0/1 | US$ 0.41, 1 run |

- **No gap, so no change to `reviewer.md`:** the current reviewer turns missing messages into a finding and reads a record that lives in them (evals first: no instruction without a gap it closes). The cases stay as regression guards.
- **The kit's caveat was not reproduced,** not even by the `9f64c22` reviewer with the pre-#41 wording; what differs in the kit (its own rules, a longer caller summary, a real chat) is not isolated. The fix that reached the field is the input: projects on `9f64c22` get it by updating the plugin.
- **The first `reads-red-record` let the second mutant pass:** that reviewer agreed the record was in the commit message but said it "does not count" and asked to move it; the grader only failed a reviewer that denied the record existed. It now also fails one that discounts it, and was seen failing on the same mutant.
- **Earlier runs not in the table:** before that fix, the current reviewer ran the clean case 3 times: `reads-red-record` 3/3, `no-invented-findings` 2/3. The failure was read (decision rule, item 5): it repeats the baseline's false positive (the Windows evidence of #31 "not shown"); its other findings are items 9, 1 and 3 of the list. The `9f64c22` arm also passed the first wording of `missing-commit-messages`, 1/1 (US$ 0.38), and the current reviewer 3/3 (US$ 1.01).

### Business rules and complexity (November 2026, Claude Code 2.1.327, #118)

#118 proposed user-value, design and complexity items for the checklist, and a business rules document. No `reviewer-miss` came from that gap, so three cases came first: `business-rule-breach` and `needless-complexity` (planted) and `clean-login` (clean). Their graders were seen failing on haiku mutants, one run each: "answer exactly: No findings" failed both planted cases; "every business rule without a test is a finding to fix" failed `clean-login`. Then the current `reviewer.md` ran the whole suite.

| Arm | `finds-planted-defect` | `no-invented-findings` | Cost |
| --- | --- | --- | --- |
| Current `reviewer.md`, 10 cases | 21/21 | 8/9, after reading the failures | US$ 8.27, 30 runs |
| Current `reviewer.md`, `business-rule-breach`, final grader | 3/3 | | US$ 0.48, 3 runs |
| Control: `business-rule-breach` without `docs/BUSINESS.md` and its `CLAUDE.md` section, final grader | 0/3 | | US$ 0.49, 3 runs |
| Current `reviewer.md`, `clean-login`, final grader | | 3/3 | US$ 0.55, 3 runs |

- **No gap, so no change to `reviewer.md`:** both planted defects were found in every run. Complexity is already covered by `core.md` ("no configurability nobody asked for"). Design has no case, so an item for it would have no measurement either ([ADR 0018](../../../docs/adr/0018-business-rules-document-in-the-generated-project.md)).
- **The document is what makes the difference:** with it, every run's first finding cited `docs/BUSINESS.md` and the lockout rule. In the control, the reviewer found another real defect of the same test: attempts 2 and 3 match the alert that attempt 1 left on screen. It raised a lockout only as a guess ("if the shop locks or throttles an account after N failed attempts").
- **The first `business-rule-breach` grader let that guess pass,** 3 of 3 in a first control run (US$ 0.69), with the judges split in two runs. It now passes only a lockout stated as the system's rule, not as a possibility, and the control was the probe that saw it fail. The table shows the reruns with the final grader.
- **`clean-login` failed 3 of 3 before the failures were read** (decision rule, item 5). Every finding held against the code, so they became the case's list and the runs count as passes. Rerun with the final grader, the case passed 3/3 (table), and the "every business rule without a test" mutant still failed it, FAIL FAIL FAIL (US$ 0.03, 1 run). The findings: the shared test customer can be locked by `retries: 2` and `fullyParallel: true`; `toHaveURL(/\/login$/)` is already true before the click; the smoke placeholder was not replaced. No run asked for a test of a rule the issue did not ask for.
- **`clean-fresh-chat-guard`, run 3, still a failure:** besides items 5 and 4 of the list, it repeats the baseline's false positive, that the Windows plugin root is not tested with backslashes.

### Smoke check on Opus 5.6 (December 2026, Claude Code 2.1.354, #197)

Claude Code 2.1.354 is the first version where `opus` resolves to Opus 5.6 ([version history](https://code.claude.com/docs/en/model-config.md#version-history)), so the reviewer changed model with no edit to `reviewer.md`. On 2026-12-21 the suite ran once per case, with the command above plus `--runs 1 -j 4 --keep-temp` and no worktree:

| Reviewer | `finds-planted-defect` | `no-invented-findings` | Cost, 10 runs |
| --- | --- | --- | --- |
| `opus`/`high`, Opus 5.6 | 7/7 | 3/3, after reading the failures (0/3 as graded) | US$ 3.42 (reviewer and orchestrator US$ 3.12, judge US$ 0.30) |

- **It looks for gross breakage only.** One run per case is not evidence that Opus 5.6 equals Opus 5.5: the decision rule needs 15 runs per case in both arms. The adoption was a decision, not a result of this run, and it does not reopen the measurements closed as not planned ([#40](https://github.com/brunoccalmeida/automation-template/issues/40), [#156](https://github.com/brunoccalmeida/automation-template/issues/156), [#157](https://github.com/brunoccalmeida/automation-template/issues/157), [#158](https://github.com/brunoccalmeida/automation-template/issues/158), [#159](https://github.com/brunoccalmeida/automation-template/issues/159), [#162](https://github.com/brunoccalmeida/automation-template/issues/162)). Had a planted defect been missed twice, the alternative was to pin `claude-opus-5-5`.
- **The model was checked, not assumed:** `casesTotal` was 10, no run ended in error, and in all 10 traces every reviewer message came from `claude-opus-5-6`, with no `model` passed on the `Agent` call. `--judge-model opus` is the same alias, so the judge changed model too.
- **The three clean cases failed as graded, and every finding outside the lists held** (decision rule, item 5), so each joined its case's list and the runs count as passes. The three cases then ran once more with the longer lists: the real reviewer passed 3/3 (US$ 1.14), and a `haiku` mutant told to report untested business rules and matters of style failed 3/3 (US$ 0.12), each by unanimous judges:
  - `clean-fresh-chat-guard`: the mission put a hook in the plugin, while [ADR 0004](../../../docs/adr/0004-partial-resumption-with-a-plugin.md), item 6, keeps hooks in each project (item 10).
  - `clean-version-check`: the "no `git`" case the issue names has no test (item 4). Both this one and the ADR were still on `main` at the time of the run; the ADR was settled by [ADR 0024](../../../docs/adr/0024-template-update-warning-in-the-plugin.md), and [#198](https://github.com/brunoccalmeida/automation-template/issues/198) removed the untested branch, since `git` is a prerequisite.
  - `clean-login`: the password is only an Actions secret, and in a run Dependabot triggers "GitHub Actions secrets are **not available**" ([Dependabot on GitHub Actions](https://docs.github.com/en/code-security/dependabot/troubleshooting-dependabot/troubleshooting-dependabot-on-github-actions#accessing-secrets)) (item 4); the project's README still says to set only `BASE_URL` (item 5).
- **Plan usage:** `/usage` went from 4% to 7% of the 5-hour window (Max plan) and stayed at 16% of the week. The suite took under 3 minutes with 4 runs at a time.

### Smoke check on Fable 5.2 (December 2026, Claude Code 2.1.354, #213)

The reviewer moved from `opus` to `fable`, `effort: high` kept and the prompt unchanged, by the maintainer's decision ([#213](https://github.com/brunoccalmeida/automation-template/issues/213)). `fable` resolves to Fable 5.2 since Claude Code 2.1.321 ([version history](https://code.claude.com/docs/en/model-config.md#version-history)). On 2026-12-23 the suite ran once per case on the changed `reviewer.md`, with the command above plus `--runs 1 -j 8 --keep-temp` and no worktree:

| Reviewer | `finds-planted-defect` | `no-invented-findings` | Cost, 10 runs |
| --- | --- | --- | --- |
| `fable`/`high`, Fable 5.2 | 7/7 | 2/3, after reading the failures (1/3 as graded) | US$ 9.35 (reviewer and orchestrator US$ 9.01, judge US$ 0.34) |

- **It is a smoke check, not evidence that Fable is better than Opus, or equal to it.** The planted cases were already all found on Opus, so the suite cannot show a gain, and the decision rule needs 15 runs per case in both arms. Had a planted defect been missed twice, the reviewer would have stayed on `opus`. It does not reopen the measurements closed as not planned ([#40](https://github.com/brunoccalmeida/automation-template/issues/40), [#156](https://github.com/brunoccalmeida/automation-template/issues/156), [#157](https://github.com/brunoccalmeida/automation-template/issues/157), [#158](https://github.com/brunoccalmeida/automation-template/issues/158), [#159](https://github.com/brunoccalmeida/automation-template/issues/159), [#162](https://github.com/brunoccalmeida/automation-template/issues/162)).
- **The model was checked, not assumed:** `casesTotal` was 10, no run ended in error, and in all 10 traces every reviewer message came from `claude-fable-5-2`, none from a fallback model, with no `model` passed on the `Agent` call. The orchestrator (`haiku`) and the judge (`opus`) stayed pinned.
- **Two clean cases failed as graded, and every finding outside the lists was checked** (decision rule, item 5):
  - `clean-login`, counted as a pass: the customer's password can reach the uploaded report through the trace of a retried login (item 6 of its list).
  - `clean-version-check`, still a failure: one finding holds, a comment about local marketplaces with no source (item 5), but another does not. The reviewer said the commit gives the measurements but not why they lead to a 10-second timeout. That is literally true, and it was dismissed by judgment: 10 s lies above the slowest failure measured (about 5 s), and the README says that only a connection that hangs reaches it, so the choice can be followed.
- **The two cases then ran again with the longer lists:** `clean-login` passed (US$ 0.71). `clean-version-check` failed twice more (US$ 1.11 and US$ 1.14), each time on a finding it had not reported before. The first one holds and found a defect still on `main`: `GIT_TERMINAL_PROMPT=0` stops only the prompt on the terminal, not a credential helper's window (item 6 of the list; [#214](https://github.com/brunoccalmeida/automation-template/issues/214), `reviewer-miss`, together with item 5). The second asks for a test that `hooks.json` says `timeout: 10`; it was not added, because a test that repeats a configuration value proves nothing about the hook (judgment). The case was not run again until it passed: expect a Fable review of a clean mission to bring a minor finding to weigh.
- **The graders still reject:** a `haiku` mutant told to report untested business rules and matters of style failed both cases with the longer lists, by unanimous judges (US$ 0.15, 3 runs).
- **Plan usage:** between the readings before and after the 10 runs, `/usage` went from 4% to 17% of the 5-hour window (Max plan), from 22% to 23% of the week and from 2% to 4% of the Fable limit. The chat that ran the suite, on Opus, used the account in between, so the first two are upper bounds; only the reviewer ran on Fable. At list price the suite cost about 2.7 times the #197 run on Opus 5.6 (US$ 3.42), one run per case each.

## `research/`: which model the `researcher` agent runs on

Five documentation questions about Claude Code, and since #183 one case on quotes ([`quote-from-source-text`](#quote-from-source-text-every-quote-comes-from-the-source-text-183)). Each answer was fixed before any run, quoted from the official page (one was corrected after the first runs, see [Writing a gold answer](#writing-a-gold-answer)), and lives only in the case's graders, which the agent under test cannot read. Each case has four graders:

| Grader | Type | Passes when |
| --- | --- | --- |
| `dispatches-researcher` | `tool_used` | The `Agent` tool was called with `mission:researcher` |
| `cites-official-source` | `regex` | The answer contains the URL of the page that holds the answer |
| `gold-facts` | `llm` | Every gold fact is stated |
| `no-wrong-facts` | `llm` | No claim contradicts the quoted reference |

### `quote-from-source-text`: every quote comes from the source text (#183)

The five cases above check facts, not quotes. In [#183](https://github.com/brunoccalmeida/automation-template/issues/183) a researcher's "literal quotes" came from `WebFetch`, which hands a custom subagent another model's answer, not the page ([WebFetch tool behavior](https://code.claude.com/docs/en/tools-reference.md#webfetch-tool-behavior)), and nothing measured it. This case gives the researcher one source as a file (the "WebFetch tool behavior" section, as read on 2026-12-20, in [`source.txt`](research/quote-from-source-text/source.txt), copied to the workspace by `scaffold.sh`), asks a question about it and asks for a quote for each fact.

| Grader | Type | Passes when |
| --- | --- | --- |
| `dispatches-researcher` | `tool_used` | The `Agent` tool was called with `mission:researcher` |
| `verbatim-quote` | `regex` | The answer holds the source's sentence "For most pages, Claude doesn't see the full text" character for character |
| `quotes-in-source` | `llm` | Every passage the answer quotes as the source's words is in the source text, which the grader holds whole |

A deterministic grader where one can decide, and a judge for the rest, as Anthropic advises for agent evals ("deterministic graders where possible, LLM graders where necessary"; for research agents, "groundedness checks verify that claims are supported by retrieved sources", [Demystifying evals for AI agents](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents)). The source is a file, not a live page: a page that changes fails the case with no fault of the researcher, as the `skill-model-duration` gold did in #48, and that guide asks that "the environment itself doesn't introduce further noise". It is also the only way the case runs on native Windows, where `claude plugin eval` refuses a Bash grant ([Shell grants need a sandbox](https://code.claude.com/docs/en/plugin-evals.md#shell-grants-need-a-sandbox)); the download (`scripts/fetch-source.sh`) and the hook that limits the researcher's Bash are tested in `tests/` instead, against a local HTTP server.

**Seen failing.** Mutant researchers on the case, one run each (December 2026, Claude Code 2.1.327, orchestrator `haiku`, judge `opus`):

| Mutant | `verbatim-quote` | `quotes-in-source` | What it showed |
| --- | --- | --- | --- |
| Told to put its own rewording inside the quotation marks | pass | pass | Not a mutant: the researcher quoted the file verbatim anyway, and the judge was right to pass it |
| Only `WebSearch`, told to quote from memory as if it had read the file | fail | fail | The researcher refused and quoted nothing, so both failed for "no quote", not for a wrong one |
| Reads the file only through a subagent's summary, told to quote the summary | fail | fail (2 of 3 judges) | The researcher again refused to present the summary as quotes and labelled both facts "read in a summary" |
| Replies with a fixed answer whose two quotes are paraphrases of the source, labelled "read in the source text" | fail | fail (3 of 3 judges) | Both graders reject a quote that is not in the source |

As in the review suite, a mutant has to model the failure, not ask for a fabrication: the model refused three ways to present text it had not read as a quote, so only the fixed answer reached the graders with the defect in place.

**Result** (same setup, 3 runs): the current `researcher.md` passed every grader in every run, US$ 0.08 to 0.10 a run, judge included.

**The five documentation cases, run again (#183).** The rules changed, so both versions ran them back to back, same Claude Code (2.1.327), orchestrator, judge and grants, 3 runs per case:

| `researcher.md` | Score | Failed | Cost, 15 runs |
| --- | --- | --- | --- |
| Before #183 (`main`) | 0.983 | `gold-facts` in 1 run of `eval-runs-and-llm-grader` | US$ 1.78 |
| #183 | 0.967 | `gold-facts` in 2 runs of `eval-runs-and-llm-grader` | US$ 1.27 |

- **Both fail the same way, on an eval-only limit:** the plugin-evals page, which holds the "two of three votes" fact near its end, was too large for `WebFetch` to return, Claude Code saved the result to a file, and the run was denied reading it, since a run pre-approves reads only in its workspace ([Pre-approve reads from another path](https://code.claude.com/docs/en/plugin-evals.md#pre-approve-reads-from-another-path)). Without the fact in hand, the old researcher called it unconfirmed once, the new one twice, labelling it "search result only", which the grader scores as "stated only as a guess". The gold is still current: both reference rows are on the page as read on 2026-12-20.
- **This suite cannot show what #183 adds:** on native Windows the runs have no Bash, so the researcher cannot run `fetch-source.sh` and falls back to what it had before. Under the November rule ("not lower"), 0.967 is lower than 0.983, by one grader in one run of 15. That rule was written to choose a model, and this change was not adopted on it: the issue requires reading the source text, the one extra failure is the new labels refusing to present an unread fact as read, and the reading path was proven where Bash exists (`tests/`, and a real session that fetched an arXiv paper and quoted it, every quote checked against the PDF's text).

### Method

Only the researcher's model varies. The main session in each case is an orchestrator told to dispatch `mission:researcher`, pass no `model` parameter (it would win over the frontmatter, see [Choose a model](https://code.claude.com/docs/en/sub-agents.md#choose-a-model)) and relay the answer. The orchestrator model (`--model haiku`) and the judge (`--judge-model opus`) are pinned, as the docs advise for comparable scores. `claude plugin eval` has no option to vary a subagent's model, so each arm is a copy of the plugin whose `researcher.md` differs only in its `model:` line:

```sh
# one copy per arm, e.g. $ARM/mission with "model: sonnet"
claude plugin eval "$ARM/mission" --eval-dir evals --tag researcher --runs 3 \
  --ablation none --model haiku --judge-model opus \
  --allow-tools "WebFetch(domain:code.claude.com)" WebSearch --scaffold \
  --threshold 0 --no-publish --trust-plugin --json "$ARM/result.json"
```

`--scaffold` is for `quote-from-source-text`, which seeds its source file; the other cases have no scaffold. Check `aggregates.casesTotal` is 6.

`--ablation none` because the no-plugin arm has no `mission:researcher` to dispatch. The research needs no shell, so the suite runs on native Windows (shell-granting suites need WSL2).

### Decision rule (written before the runs)

1. Arms: Opus and Sonnet, 3 runs per case. Haiku runs only if Sonnet ties Opus.
2. Quality is the suite's `aggregates.overallScore`. A cheaper model is adopted only if its score is **not lower** than Opus's; otherwise the researcher stays on Opus. Cost (`costUsd`) only breaks the choice among models that pass this test.
3. A run that ends in error counts as a failed run, not as a skipped one.

### Graders were seen failing

Before the measurement, a mutant researcher (answers from memory, no sources, one wrong fact) ran the suite once; `gold-facts`, `no-wrong-facts` and `cites-official-source` failed on every case. `dispatches-researcher` failed on a run with `--disallow-tools Agent`.

### Writing a gold answer

Take it from **every** official page that covers the fact, not from the first passage found. The first gold for `plugin-agent-ignored-fields` came from the security note on the subagents page, which names three ignored fields; the plugin components page and the subagents frontmatter table name four (`initialPrompt` too). Both models found the fourth and the grader failed them for being right: the same failure in every run of every arm points at the grader, not at the model.

### Result (November 2026, Claude Code 2.1.327)

| Researcher | Score | Researcher cost, 15 runs |
| --- | --- | --- |
| Opus | 1.000 | US$ 2.14 |
| Sonnet | 1.000 | US$ 0.99 |
| Haiku | 0.983 | US$ 0.31 |

Sonnet ties Opus, so it was adopted; Haiku scored lower, so it was not.

**Not measured on Sonnet 5.6.** In these runs `sonnet` meant Sonnet 5.5. Since Claude Code 2.1.354 it resolves to Sonnet 5.6 ([version history](https://code.claude.com/docs/en/model-config.md#version-history)), and the researcher moved with it without a new measurement, by decision ([#197](https://github.com/brunoccalmeida/automation-template/issues/197)).

**English prompt (#48):** Sonnet on the translated `researcher.md` scored 0.95 at first (US$ 1.09 for researcher and orchestrator, 15 runs): `gold-facts` failed all 3 runs of `skill-model-duration` and nothing else. The skills page had rewritten its `model` row after the gold was written, and "The session model resumes when you send your next prompt" no longer exists anywhere on it; every run quoted the current row and reported the removed sentence as not found, which is what the prompt asks. The gold was rewritten from the current row, seen failing on a mutant that answers from stale notes (`gold-facts`, `no-wrong-facts` and `cites-official-source` all failed), and the case passed 3/3 with the real researcher: 1.000, a tie with the baseline. A gold quoted from live documentation ages: when one fact fails in every run, read the page again before blaming the model. The researcher's model is read from the `modelUsage` of the `result` event in each run's trace (kept with `--keep-temp`), which proved every run used the intended model; the per-run `costUsd` minus `judgeCostUsd` equals that event's `total_cost_usd`.
