# Spike: why text and scope findings escape the author's self-check

- **Issue:** #218
- **Date:** 2026-12-23
- **Timebox:** one session; no rule, skill or reviewer instruction changed

## Question

The reviewer still finds many text and scope errors after the author's self-check in `close-mission` step 5. Why did each one escape, and what would stop it: a machine check, less repeated information, a different self-check, or nothing beyond the reviewer?

## Answer

- **`scope-gap`: the self-check asks for proof in a document that does not exist yet.** Step 5 wants each criterion to point to "the diff or the PR", but the pull request body is written in step 6, after the review. The check also leaves no output, so a skipped item looks the same as a met one. In 53 of 63 findings the missed item was written in the issue as a criterion, checklist item, scope line or numbered point.
- **`unverified-claim`: the author had the evidence and still wrote something else.** That is 68 of 93 findings. The check asks whether a source exists; these sentences had one, or could have had one, and did not match it. No machine check we measured helps, so this group stays with the reviewer.
- **`stale-sibling`: the check searches for the old value, and the stale sentence usually does not contain it.** That is 41 of 51 findings, although the two readers agreed less on this class. The wider searches we measured are too noisy, and fewer copies would reach only part of it, so most of this group stays with the reviewer.
- **`missing-caveat`: a shorter copy dropped a limit that the original states.** That is 16 of 25, 15 of them in one project.

Two changes are recommended, under [Next step](#next-step).

## What was tried

- **Population.** The 137 merged pull requests that recorded a `class:` when #218 was opened (2026-12-23, 15:00 UTC), in five repositories: `automation-template` (template), `playwright-qa-starter-kit` (kit), `playwright-nextjs-e2e-ci` (nextjs), `uat-automation-framework` (uat) and `supabase-app-hardening` (supabase). A reference such as kit#138 is pull request 138 of that repository.
- **Findings.** 232 entries fixed after the reviewer: 93 `unverified-claim`, 63 `scope-gap`, 51 `stale-sibling`, 25 `missing-caveat`. The issue counted 231, with one `unverified-claim` fewer here and one more in the self-check list. The total of that class is the same in both counts; which entry moved was not found.
- **Reading.** The main session read every entry and gave each one cause. For `scope-gap` it also read the issue behind each pull request, to see where the missed item was asked for.
- **Second reader.** A separate agent classified the same entries from the same definitions, without seeing the first labels.
- **Machine checks.** The candidates that read a diff ran over the final diff of all 137 pull requests, except the quote check, which ran on the 20 most recent of the template. The checkbox check has no past table to read, so its false alarms were counted on the checkboxes of the issues those pull requests closed.

## Findings

### 1. Why each finding escaped

Counts are the first reader's, with the second reader's in parentheses.

| Class | Why it escaped | Findings | Example | What applies |
| --- | --- | --- | --- | --- |
| `unverified-claim` | Contradicted by a file, count or run the author could open | 40 (41) | supabase#124: "87 files" extracted, the run extracted 88 | Reviewer |
| `unverified-claim` | Wider than the evidence: a dropped condition, or an inference written as fact | 28 (28) | kit#124: a rule made from one run in which two things changed | Reviewer |
| `unverified-claim` | Source or record missing; nothing shows the sentence is false | 22 (20) | template#160: a benchmark cited with no URL | Self-check, on a draft of the record |
| `scope-gap` | Item listed in the issue; only the record lacked it | 33 (34) | uat#200: the comparison the issue asks for was only in the conversation | Machine: one row per item |
| `scope-gap` | Item listed in the issue; the deliverable lacked it | 20 (18) | supabase#38: "every finding has every field", and three findings did not | Machine for the row, reviewer for its truth |
| `scope-gap` | Asked elsewhere in the issue, or not in it | 10 (11) | supabase#111: a scenario described only under "Observed" | Reviewer |
| `stale-sibling` | A sentence became false but does not contain the old value | 25 (15) | template#161: a sentence about what `ship-pr` never does | Fewer copies where possible, otherwise reviewer |
| `stale-sibling` | A new fact that another document should now mention | 16 (16) | template#187: two new tools missing from the `test` contract | Fewer copies where possible, otherwise reviewer |
| `stale-sibling` | The old value was there; the search was skipped, too narrow or misjudged | 5 (11) | supabase#148: the search left out the file just edited | Self-check, as it is |
| `stale-sibling` | The state changed outside the repository | 2 (2) | supabase#129: an issue's label changed | Reviewer |
| `missing-caveat` | A shorter copy dropped a limit stated elsewhere | 16 (15) | supabase#107: README rows without the report's open items | Fewer copies |
| `missing-caveat` | The limit was not written in the place that owns the fact | 8 (6) | supabase#51: a test that depends on a live external service | Reviewer |
| All | Could not be classified | 7 (14) | nextjs#138: a readability note | |

The extraction dropped the text of one entry (nextjs#139). The first reader took it from the pull request body; the second reader's label for it is left out, so the second counts add up to 231.

**Agreement between the readers** (Cohen's kappa, where 1 is full agreement and 0 is chance):

| Class | Same code | Kappa |
| --- | --- | --- |
| `unverified-claim` | 87 of 92 | 0.92 |
| `scope-gap` | 57 of 63 | 0.85 |
| `missing-caveat` | 22 of 25 | 0.77 |
| `stale-sibling` | 38 of 51 | 0.65 |

For `stale-sibling`, the readers split on whether a wider search would have found the sentence. The share no search would find is 41 of 51 for one and 31 of 51 for the other.

### 2. Why the `scope-gap` self-check catches so little

It caught 7 before the reviewer and let 63 through. The other two large classes are close to even: 100 against 93, and 63 against 51.

1. **It runs before its evidence exists.** 39 of the 63 were fixed by changing only a record: the pull request body, a commit message, the plan, the summary or an issue. The author of uat#200 says so: it "slipped because the comparison was planned for the PR body, written after the reviewer". Some of these may not be author errors at all, only a record not yet written. The entries do not let us count how many.
2. **It leaves no trace.** `stale-sibling` has a command to run. `scope-gap` is an instruction to compare two texts, and since [#170](https://github.com/brunoccalmeida/automation-template/issues/170) a met criterion is not recorded. Nobody can see that an item was skipped.
3. **The items are known.** 53 of the 63 were listed in the issue (52 for the second reader), so the author did not have to infer them.

The same ordering affects claims. 16 of the 93 `unverified-claim` findings (one reader's count) were in a commit message, an issue comment or the mission record, while the check covers "each sentence the diff adds".

### 3. What a machine could check

A merged diff has already been reviewed and fixed, so an alert on it is counted as false. A few could be real errors nobody found.

| Check | Findings it could cover | Alerts on past pull requests | Verdict |
| --- | --- | --- | --- |
| Each checkbox of the closed issue has a row in the record | Up to 47: 6 of the 53 listed items were plain bullets or numbered points | 8 of 405 checkboxes: 7 only say that the gates are green, and 1 had been half withdrawn. Another 6 pull requests only reference an issue with checkboxes, so the check has to look at closed issues only | Recommended |
| A removed value (path, version, code name) still appears elsewhere | 5 to 11 | 188 values in 65 of 137 pull requests, 2,768 lines. In a random sample of 30, no line was visibly stale | Too noisy |
| A Markdown file names a changed file and was not updated | 29 of the 38 `stale-sibling` findings whose file could be identified | 1,224 files, median 6 per pull request, at least one in all 137 | Too noisy |
| An added sentence uses "every", "only", "never" or similar | At most the 28 too-wide claims | 1,660 sentences in 103 pull requests | Too noisy |
| An added line names an external tool and has no link, issue or run | At most the 22 with no source | 366 lines in 71 pull requests | Too noisy |
| A quoted sentence exists in the page it links to | 1 or 2 | 3 of 41 quotes. Two are false (the page has a link inside the sentence); the third was not resolved | Works, covers too little |

- The removed-value check automates the search the author already does. It would not reach the 41 findings that search cannot see.
- The file-name check has the best reach on stale text, but about 40 files would be flagged for each finding.
- The checkbox check proves that a row exists, not that the row is true. In 23 of the 128 pull requests that close an issue, the issue has no checkbox, and the check would say nothing.
- Its false alarms are an estimate from the issues' text. How often it would reject a correct record is only known once records have the table.

### 4. Repeated information

- **The session summary** is named in at least 18 of the 232 findings: 10 `stale-sibling` and 8 `unverified-claim`. The template's has about 7,100 words. Its own first paragraph says it keeps only "the **state** and the **next mission**", but its table retells what each mission delivered, which pull requests and ADRs already hold. Cutting that retelling would reach few of the 18: 5 are in rows that retell (template#122, #129, #130, #150 and #161). The others are in rows that hold state, such as the next mission, a pitfall or the work pending in each project.
- **The audit report and README of supabase** hold 15 of the 16 dropped caveats. That project has had its own rule and test since supabase#110, and 5 more came after it.

### 5. What the author did about each finding

207 of the 232 (89%) ended in `action: none`. In about half of those (117, by keyword search) the reason given is that a check or rule already covers the class. So the usual answer to an escape was that the check exists, not why it did not work. Since [#206](https://github.com/brunoccalmeida/automation-template/issues/206) the record asks that question, but only for `logic-gap` and `red-not-seen`.

### 6. The two hypotheses of the issue

- **The same fact is written in too many places: supported for `missing-caveat`, in part for `stale-sibling`.** 16 of 25 dropped caveats are copies. For stale text the readers agree less, and the session summary explains only some of it.
- **The author checks the text with the same assumptions used to write it: consistent with the data, not shown.** In 68 claims the evidence was available and the check still passed. But several authors say that they did not apply the check to that sentence at all (template#97, supabase#137), which is a different cause. A one-line record cannot tell the two apart.

## Limits

- **The two readers are both Claude models.** They agree on how to apply the definitions, which does not prove the causes are right. No person labelled the entries.
- **The text is the author's own account.** It was written by the session that made the error, often in one line.
- **Coverage is an upper bound.** "Up to 47" counts findings of the right kind, not findings a check would have stopped.
- **The reviewed version was not rebuilt.** Alerts were counted on the merged diff, so real hits that the review had already fixed are missing from the counts.
- **The file-name check's reach is optimistic.** It was tested against files changed in the final diff, some of them changed because of the review.

## Next step

Two changes, listed by findings covered. The maintainer approved both on 2026-12-23, to be done in the opposite order: the session summary first ([#229](https://github.com/brunoccalmeida/automation-template/issues/229)), because it is text only and every mission reads it, then the table ([#230](https://github.com/brunoccalmeida/automation-template/issues/230)).

1. **Write the mission record before the review, with one row per item of the issue.**
   - **What changes:** `close-mission` drafts the pull request body in step 5. The draft has a table with each item, where it is met, or why it is not. A script fails when a checkbox of the closed issue has no row. The self-check also covers the draft, and the reviewer receives it.
   - **Covers:** up to 53 `scope-gap` findings with the table, of which the script can enforce up to 47. It also brings the 16 claims outside the diff under the self-check.
   - **Cost:** about 4 rows per pull request (405 checkboxes in the 105 that close an issue with checkboxes), one script, and a longer reviewer input. The largest cost is the review eval suite, which has to run because the reviewer's input changes: one arm of 150 runs is estimated at 120% to 195% of a 5-hour usage window on Fable, and the baseline runs again with it ([evals README](../../plugins/mission/evals/README.md)). Keeping the draft away from the reviewer avoids that cost and keeps the table, the script and the self-check, but the reviewer would go on reporting records it cannot see. [#230](https://github.com/brunoccalmeida/automation-template/issues/230) starts that way.
   - **Earlier decision:** the [retrospective](2026-12-12-reviewer-findings-retrospective.md) declined to give the reviewer a draft, because only 6 false positives supported it, and warned that the draft carries the author's framing. The 39 record-only findings are new evidence; the warning still holds.
2. **Cut the retelling from this repository's session summary.**
   - **What changes:** the rows that retell delivered missions keep only links to the ADRs and issues.
   - **Covers:** up to 5 findings. The better reason is that this file, about 7,100 words, is read at the start of every mission. About half of it is history and past decisions.
   - **Cost:** one text-only mission. Before a line is removed, it has to be found in a pull request or an ADR.

**What practice says about the two changes** (sources read in their own text on 2026-12-23):

- **A row per requirement is established practice, called traceability.**
  - ISTQB, [Foundation syllabus v4.0.1](https://www.istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf), 1.4.4: "Traceability of test cases to requirements can verify that the requirements are covered by test cases."
  - NASA, [SWE-052](https://swehb.nasa.gov/display/SWEHBVD/SWE-052+-+Bidirectional+Traceability): the matrices "help ensure that all the required software requirements (only what is required is developed) are addressed".
- **Showing evidence instead of stating success** is what Claude Code's [best practices](https://code.claude.com/docs/en/best-practices.md) ask of the agent: "ask Claude for *evidence*: the command it ran and its output". The same page tells a separate reviewer to check the diff against the plan and that every requirement is implemented.
- **Checking the rows by script:** ISTQB, 4.4.3, says that checklists "should not contain items that can be checked automatically".
- **Evidence against:** in [Braz et al., ICSE 2022](https://arxiv.org/html/2202.04586), a checklist "does not significantly improve the outcome further" once reviewers are told what to focus on. That study is about people looking for security flaws, not about an author proving each requirement, but it is a reason to measure the result.
- **Cutting repeated text:** Google's [documentation best practices](https://google.github.io/styleguide/docguide/best_practices.html) say to "Cut out everything unnecessary, including out-of-date, incorrect, or redundant information". Anthropic, on [context engineering](https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents), says that as the context grows, "the model's ability to accurately recall information from that context decreases".
- **Judgment, with no source found:** doing this in the pull request body, before the review, for one maintainer with an AI author, and how many findings it would prevent.

**Not recommended:**

- **A new rule for claims.** The largest group (68) already has a rule that covers it, and the machine checks for it are noise. The reviewer catches these before the merge.
- **A wider search for stale text.** The two searches measured produce far more alerts than findings.

**How to tell whether the first change worked:** compare `scope-gap` findings fixed after the reviewer with today's 63 in 137 pull requests (0.46 each), once 15 pull requests carry the table. The missions differ, so this is an indication, not proof.
