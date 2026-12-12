# Spike: what the reviewer's recorded findings show across merged pull requests

- **Issue:** #166
- **Date:** 2026-12-12
- **Timebox:** one session; reading of pull request bodies only, with no eval run, no hand label of right or wrong, and no change to [`reviewer.md`](../../plugins/mission/agents/reviewer.md) or to `close-mission`

## Question

Over the missions already merged, does `mission:reviewer` find things that matter, and which of its checks, and of the `close-mission` self-checks, earn their place? The answer comes from what each mission recorded in its pull request body, not from the eval suite's planted cases.

## What was tried

- **Population.** Every merged pull request of the six repositories of the maintainer that use the `mission` plugin and have merged pull requests: `automation-template` (template), `playwright-qa-starter-kit` (kit), `playwright-nextjs-e2e-ci` (nextjs), `uat-automation-framework` (uat), `doc-intake-pipeline` (doc-intake) and `supabase-app-hardening` (supabase). The seventh project that uses the plugin, `carreira`, has no merged pull request. The bodies were read on 2026-12-12 with `gh pr list -R <repo> --state merged --limit 1000 --json number,title,body,mergedAt,author,labels`, saved to files and parsed by a script, so no body was printed whole. A reference such as supabase#144 below means pull request 144 of that repository (`https://github.com/brunoccalmeida/supabase-app-hardening/pull/144`).
- **Three record formats**, because the record changed over time:
  - **A, four lists:** self-check, fixed, false positives, false negatives, with `class:` on each self-check and fixed entry (since [#62](https://github.com/brunoccalmeida/automation-template/issues/62); first merged on 2026-11-27).
  - **B, three lists:** fixed, false positives, false negatives, with no self-check and no class (since template#41, 2026-11-22).
  - **C, older or free form:** a reviewer section or sentence with its own outcome words ("fixed", "discarded", "kept", "answered here").
- **How entries were counted.**
  - One review per pull request with a record, even when the record describes two passes.
  - Formats A and B, by script: an entry is a top-level bullet under the list's label; a list that says "none" has no entries. A fixed bullet with several `class:` tags counts once per tag (one case, template#164). A self-check bullet is a catch when it has `class:`, and a dismissal when it says `dismissed` or names a class with a clean result and has no `class:`. Two bullets that are notes were left out (template#144, kit#124). An entry that bundles two findings in one bullet counts once (kit#67 and kit#100, for example).
  - Format C, by reading each record: **fixed** when the record says fixed, applied or accepted with a change; **dismissed** when it says discarded, dismissed, not a defect or no change; **other outcome** when the finding was kept by decision, documented as a limit, moved to an issue or answered by the pull request body.
- **Where the raw counts are.** The script, the hand tally of format C and the per-pull-request counts are in the body of the pull request of #166, the same place #62 keeps its per-pull-request table. The script is throwaway and is not merged.
- **Checks 4 and 5** of the reviewer have no class of their own, so their findings were looked for with a keyword search over the fixed entries (waits, polling, races; isolation, leftovers, order, shared state), and each hit was read.

## Findings

### Limits of every number below

- **The labels are an approximate ground truth.** The author of the mission (the main session, with the maintainer's approval) decides what is fixed and what is a false positive. Nobody independent checked either list. The [#154 report](2026-12-11-reviewer-agent-practices.md) set aside the acceptance rate as the main metric for this reason.
- **The volume is low and comes from one maintainer.** 302 reviews, 111 of them in the current format. Every figure is a description of this history, not a statistic: no rate below should be read as an estimate with a known error.
- **Recall is only bounded from below.** A defect nobody found is in no list. The false negatives are the misses someone happened to find later.
- **Format C was tallied by hand** from outcome words that differ between records, so its three columns can be off by a few entries.
- **The class is the author's.** It names the author's error, not the reviewer check that found it; the mapping from class to check in the answer is this report's judgment.

### 1. Population and formats

| Repository | Merged | Dependabot | Human | A | B | C | No reviewer record | Reviews |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| doc-intake | 48 | 1 | 47 | 0 | 0 | 44 | 3 | 44 |
| kit | 64 | 6 | 58 | 9 | 26 | 20 | 3 | 55 |
| nextjs | 64 | 13 | 51 | 20 | 0 | 17 | 14 | 37 |
| supabase | 86 | 19 | 67 | 51 | 14 | 2 | 0 | 67 |
| template | 71 | 6 | 65 | 26 | 30 | 8 | 1 | 64 |
| uat | 117 | 13 | 104 | 5 | 0 | 30 | 69 | 35 |
| **Total** | **450** | **58** | **392** | **111** | **70** | **121** | **90** | **302** |

The reviews run from 2026-11-02 to 2026-12-12.

How the pull requests outside formats A and B were treated:

- **Dependabot (58):** left out. They are not missions and are not reviewed by `mission:reviewer`.
- **Format C (121):** counted as reviews, and their findings counted by the hand tally. They have no self-check, no class and no false-negative list. Two of them (nextjs#30, nextjs#52) say a review ran and point to the session summary for its findings, so they count as reviews with no entries.
- **No reviewer record (90):** not counted as reviews. Whether a review ran is not known from the body, except template#13, which says it was skipped. The 69 of the uat are 56 merged before its reviewer agent existed (uat#102, 2026-11-02), uat#102 itself, 8 pull requests that only copy a mission's record into the session summary, and 4 others. The 14 of nextjs are 11 from its first two days (2026-11-08 and 2026-11-09) and 3 later ones.

### 2. The lists

Formats A and B (181 reviews, counted by script):

| Format | Repository | Reviews | Self-check catches | Self-check dismissed | Fixed | False positives | False negatives | Reviews with a fixed entry | Reviews with no finding |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | kit | 9 | 11 | 6 | 23 | 1 | 0 | 8 | 1 |
| A | nextjs | 20 | 26 | 15 | 36 | 2 | 0 | 15 | 5 |
| A | supabase | 51 | 126 | 25 | 131 | 9 | 8 | 46 | 5 |
| A | template | 26 | 39 | 11 | 59 | 6 | 1 | 23 | 2 |
| A | uat | 5 | 8 | 4 | 4 | 3 | 0 | 2 | 1 |
| A | all | 111 | 210 | 61 | 253 | 21 | 9 | 94 | 14 |
| B | kit | 26 | n/a | n/a | 47 | 10 | 2 | 23 | 2 |
| B | supabase | 14 | n/a | n/a | 67 | 3 | 3 | 14 | 0 |
| B | template | 30 | n/a | n/a | 64 | 5 | 2 | 27 | 2 |
| B | all | 70 | n/a | n/a | 178 | 18 | 7 | 64 | 4 |
| **A and B** | all | **181** | **210** | **61** | **431** | **39** | **16** | **158** | **18** |

"No finding" means no fixed entry and no false positive. The 39 false positives are in 35 reviews and the 16 false negatives in 14.

Format C (121 reviews, 119 with counts, tallied by hand):

| Repository | Reviews | Fixed | Dismissed | Other outcome | Reviews with no finding |
| --- | --- | --- | --- | --- | --- |
| doc-intake | 44 | 181 | 13 | 26 | 0 |
| kit | 20 | 58 | 4 | 4 | 1 |
| nextjs | 17 | 25 | 8 | 8 | 1 |
| supabase | 2 | 7 | 1 | 0 | 0 |
| template | 8 | 22 | 1 | 3 | 1 |
| uat | 30 | 62 | 8 | 10 | 2 |
| **Total** | **121** | **355** | **35** | **51** | **5** |

Taken together, the records hold 911 findings with an outcome: 786 fixed (86%), 74 dismissed as false positives (8%) and 51 with another outcome (6%). 277 of the 300 reviews with counts (92%) produced at least one finding, and 158 of the 181 in formats A and B (87%) produced at least one that was fixed. These shares describe what the author accepted, under the limits above.

The fixed findings are not only wording. Examples of defects in behaviour, each fixed before the merge:

- supabase#144: a race let a cascade delete an appointment booked between a move and a delete; fixed with `FOR UPDATE`.
- template#150: a Windows PowerShell recipe in the rules checked `$?`, which stopped runs that had passed.
- doc-intake#62: one unreadable document discarded the documents already paid for, and the next run paid again.
- doc-intake#78: a file name starting with `-`, `+`, `@` or `=` made a whole folder fail.
- uat#151: `git push origin master --no-verify` escaped the agent's deny rule.
- kit#41: the adapting guide let the nightly run send a client's credentials to the demo site.

**Before and after the self-check.** Format B has no self-check and format A has it, so the fixed entries per review can be set side by side: template 2.1 then 2.3, kit 1.8 then 2.6, supabase 4.8 then 2.6, and the three together 2.5 (178 in 70 reviews) then 2.5 (213 in 86). The missions differ between the two periods (the 14 format-B reviews of supabase are the first missions of an audit), so this is not a measured effect. What it does show is that the reviewer kept finding about as much after the author started checking first.

### 3. By class (format A only)

| Class | Self-check catches | In reviews | Self-check dismissed | Fixed after the reviewer | In reviews |
| --- | --- | --- | --- | --- | --- |
| `unverified-claim` | 89 | 64 | 13 | 71 | 48 |
| `stale-sibling` | 52 | 48 | 33 | 41 | 35 |
| `red-not-seen` | 45 | 40 | 5 | 22 | 21 |
| `scope-gap` | 5 | 5 | 10 | 56 | 39 |
| `logic-gap` | 8 | 8 | 0 | 24 | 23 |
| `missing-caveat` | 2 | 2 | 0 | 22 | 13 |
| `rule-breach` | 2 | 2 | 0 | 11 | 9 |
| `text-defect` | 2 | 2 | 0 | 2 | 2 |
| `masked-exit-code` | 2 | 2 | 0 | 0 | 0 |
| `autolink-reference` | 2 | 2 | 0 | 0 | 0 |
| `invalid-markup` | 1 | 1 | 0 | 0 | 0 |
| `typo`, `closing-keyword`, `ephemeral-evidence`, `wrong-measurement-point` | 0 | 0 | 0 | 1 each | 1 each |
| **Total** | **210** |  | **61** | **253** |  |

- More than half of what the reviewer got fixed is about the truth of the written record: `unverified-claim`, `stale-sibling` and `missing-caveat` are 134 of 253 (53%). `scope-gap` is 56 (22%), `logic-gap` 24 (9%), `red-not-seen` 22 (9%) and `rule-breach` 11 (4%).
- All 22 `missing-caveat` fixes are in supabase, whose public report and README repeat each finding's status in several places (supabase#108).
- Four class names are not in the plugin README's [Author errors](../../plugins/mission/README.md#author-errors) table: `typo` (template#144, a form of `text-defect`, already noted in template#150), `autolink-reference` (nextjs#92, nextjs#135), `ephemeral-evidence` and `wrong-measurement-point` (kit#130). The three coined in other projects have no proposal issue in this repository; [#167](https://github.com/brunoccalmeida/automation-template/issues/167) triages the four.
- False positives and false negatives carry no class in the record (four false-negative entries of supabase add one), so sections 4 and 5 group them by reading.
- Formats B and C have no class. The README's baseline already classed the 34 format-B and older pull requests of the template up to #95, once per pull request; that reading was not redone.

### 4. False positives

The 39 false positives of formats A and B, grouped by this report's reading of each entry:

| Kind | Entries | What it is |
| --- | --- | --- |
| Evidence the reviewer could not see | 14 | The record existed where the reviewer could not read it: a commit body, the pull request body not yet written, or a state outside the diff |
| A factual doubt that a check refuted | 13 | The reviewer doubted a claim about a tool or a run, and the documentation or a command showed the claim held |
| A judgment on scope, a rule or severity | 12 | Dismissed with a reason: the project's rule says otherwise, the commit message does not reach the main branch, YAGNI |

- **The first kind has a known cause, and most of it is fixed.** Eight of the 14 are the kit's format-B reviews of 2026-11-27 to 2026-11-29, each about a RED record that sat in a commit body; six of them say the reviewer could not read it. [#110](https://github.com/brunoccalmeida/automation-template/issues/110) gave the reviewer the commit messages on 2026-11-29, and no later entry says so. Format C shows the same cause earlier: in 31 of its 119 reviews (21 of the 44 of doc-intake) the reviewer asked for a RED or probe record that the pull request body held or then received.
- **What remains of it is the pull request body.** The other six are all in format A (template#97, template#124, nextjs#109, supabase#127, supabase#129, uat#195): the finding was answered by the mission record, which is written after the review, or by a state the diff does not show.
- **The second kind follows from the reviewer's tools.** It has `Read`, `Grep` and `Glob`, so it cannot open a documentation page or run a command; a doubt about an external fact can only come back as a finding.
- In format A the 21 false positives are in 19 of the 111 reviews, about one review in six.

### 5. False negatives and `reviewer-miss`

The false-negative lists hold 16 entries in 14 pull requests (reading of each entry):

- **9 point at an earlier mission** whose review let the defect through: template#122, and supabase#71, #80, #81, #98, #102, #107, #110 and #112. Two pairs describe the same defect, once when found and once when fixed (supabase#80 and #81; supabase#102 and #112).
- **5 were found later in the same mission**, by the user, by the author or by a second check: template#47, template#58, supabase#36, supabase#110 and supabase#138. In supabase#138 the reviewer named the gap itself and dismissed it.
- **2 are not misses** (kit#85): they read as reviewer suggestions that were deferred, filed under the wrong list.

The `reviewer-miss` label exists in the template, the kit and supabase. Nothing carries it in the kit, and nextjs, the uat and doc-intake do not have the label.

| Where | Shipped by | What escaped |
| --- | --- | --- |
| template [#39](https://github.com/brunoccalmeida/automation-template/issues/39) | template#31, #33 | Four defects found while building the eval answer key: `close-mission` step 7 had nobody to run it, a stale "do not report" line in `REVIEW.md`, hook tests that skipped silently without `sh` or `git`, and a stale CI comment |
| template [#51](https://github.com/brunoccalmeida/automation-template/issues/51) | template#31, #33 | Nine hook tests never seen failing on their own assertion; their only RED was an error before any assertion. Found by the eval suite |
| template [#110](https://github.com/brunoccalmeida/automation-template/issues/110) | every mission until then (seen in kit#92) | The reviewer received only the diff, so its check of the RED record rested on the caller's summary. A second review with the commit messages found six gaps, four of them behaviours with no RED |
| template#122 (pull request) | template#121 | One summary row listed six projects using the plugin and another seven |
| supabase#69 | supabase#36 | A misquoted source behind a caveat, and a factor score that is not on the rating's list |
| supabase#71 (pull request) | supabase#68 | A CLI command cited without the flag it requires |
| supabase#79 | supabase#49 | The report's tables still showed a finding as open after its section said fixed |
| supabase#93 | supabase#55, #86, #89 | README rows that dropped the report's open items |
| supabase#101 | supabase#41 | A test of a row-level security policy that a `UNIQUE` constraint stopped first, so it passed with the policy off |
| supabase#108 | supabase#55, #76, #78, #84, #89 | Public text without the report's caveats, in seven pull requests; in supabase#107 the reviewer found 8 such gaps after the author's own check, 3 of them shipped by earlier reviewed missions |

What escaped has the same shape as what was caught: a record that does not follow a change (the most frequent), a claim without its source, and a test that cannot fail. The reviewer catches part of each class and not all of it. That is the only thing these entries can say about recall: they bound it from below, and the misses cluster where one fact is written in many places.

### 6. Dismissed self-check entries (the counts #151 and #136 ask for)

The 61 `dismissed` entries of format A, by this report's reading of each one:

| Class | Dismissed | Clean result | Hits found and kept, each with a reason | A catch written as a dismissal | Judged not to apply | Wrong dismissal |
| --- | --- | --- | --- | --- | --- | --- |
| `stale-sibling` | 33 | 13 | 19 | 1 | 0 | 0 |
| `unverified-claim` | 13 | 12 | 0 | 1 | 0 | 0 |
| `scope-gap` | 10 | 10 | 0 | 0 | 0 | 0 |
| `red-not-seen` | 5 | 3 | 0 | 0 | 1 | 1 |
| **Total** | **61** | **38** | **19** | **2** | **1** | **1** |

- **A clean result** says the check ran and found nothing to change: a `git grep` with no stale hit, each claim with its source, each criterion mapped to the diff, no assertion added.
- **Hits kept with a reason** are old values that stay on purpose: a history section, a dated decision record, a sentence that is still true. `close-mission` step 5 asks for exactly this record ("update every hit, or keep it with the reason in the PR").
- **57 of the 61 are one of these two.** None is a false alarm that cost a correction. The nearest to noise is one `red-not-seen` flag judged not to apply (supabase#84). The wrong dismissal (nextjs#117) is a miss of the self-check, which the reviewer then caught.
- **For [#151](https://github.com/brunoccalmeida/automation-template/issues/151) (`stale-sibling`):** 33 dismissals in 33 reviews, 32 of them clean results or kept hits and one a catch under the wrong word (supabase#98), against 52 self-check catches in 48 reviews and 41 more fixed after the reviewer in 35.
- **For [#136](https://github.com/brunoccalmeida/automation-template/issues/136) (`scope-gap`):** 10 dismissals in 10 reviews, all of them criteria recorded as met, against 5 self-check catches in 5 reviews and 56 fixed after the reviewer in 39. The self-check of this class is not noisy, but it is the one that catches least: the reviewer found eleven scope gaps for each one the author found first.
- **Over the whole history, all repositories pooled, the expiry test does not fire:** each class appears in more reviews than its dismissals do (`stale-sibling` 65 against 33, `scope-gap` 40 against 10, of 111). It fired on windows of 15 pull requests of one repository: 3 against 4 in #151 and 2 against 3 in #136.
- **The expiry query misses a few entries.** Its pattern `(class|dismissed): ([a-z-]+)` saw 31, 11, 9 and 4 of the 33, 12, 10 and 5 reviews with a dismissal of each class. It does not match a class name in backticks after the colon (nextjs#117, four entries) or a clean result written without the word (template#121).

### 7. Published resolution rates, as a loose reference

The #154 report cites two rates measured on deployed reviewers: RovoDev's comments were resolved 38.70% of the time, against 44.45% for human comments ([arXiv 2601.01129](https://arxiv.org/html/2601.01129v1)), and AutoCommenter's about 40% ([arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)). The share fixed here is 86% (92% in formats A and B).

The figures are not comparable, and the difference says nothing about the quality of this reviewer:

- Here the author is an agent that `close-mission` tells to "Fix the findings that hold", in the same session, before the pull request exists, when a fix costs least. Those rates come from systems deployed at Atlassian and Google (section 3 of the #154 report). This report did not reread the papers, and assumes their comments went to the developers of each change, who decide for themselves.
- Here the same party writes the change and the label "fixed" or "false positive".
- More than half of the fixes here are a sentence, a source or a record added to a document, which is cheap to accept.
- Here every review is of one maintainer's missions, and the volume is low.

## Answer

**The reviewer finds things that matter.** Over the 300 reviews with counts it produced 786 findings that the author fixed, in 266 of them (89%), and they include defects in behaviour next to the corrections of the record. The false positives are few (74, 8% of the findings) and most have a cause outside the checklist: evidence the reviewer was not given, or a fact it has no tool to verify. Its known misses are of the same classes it catches, so it lowers the number of these defects and does not remove them.

What the history shows about each check. The mapping from class to check is this report's judgment:

| Check | What the history shows |
| --- | --- |
| Reviewer 1, scope | **Produces fixed findings.** `scope-gap` is 56 fixed entries in 39 of 111 reviews, and the author's own check caught only 5. Little noise: 4 of the 39 false positives are about a criterion or scope |
| Reviewer 2 and 3, tests prove behaviour and RED recorded | **Produce fixed findings**: `red-not-seen`, 22 in 21 reviews, after 45 self-check catches. Check 3 was the main source of noise while the reviewer could not read the record (31 format-C reviews and 8 format-B false positives); that stopped with #110. The two largest known misses are here too (template#51, supabase#101) |
| Reviewer 4, wait for the final state | **Rarely fires, no noise.** Three fixed entries in formats A and B (template#42, supabase#106, supabase#143) and one in format C (nextjs#26); a lower bound, from a keyword search |
| Reviewer 5, isolation | **Rarely fires, no noise.** Two in formats A and B (supabase#41, supabase#137) and three in format C (doc-intake#14, doc-intake#21, kit#16); a lower bound, from a keyword search |
| Reviewer 6, justified deviations, documentation follows, claims cite a source | **Produces the most fixed findings**: `unverified-claim`, `stale-sibling` and `missing-caveat`, 134 of 253. Also the source of the 13 false positives where a doubted fact held |
| `REVIEW.md` and project rules | **Produce fixed findings**: `rule-breach`, 11 in 9 reviews (template 5, supabase 6). Not broken down by `REVIEW.md` line |
| Outside the six checks | `logic-gap`, 24 fixed in 23 reviews: defects in behaviour, which the reviewer's closing instruction ("findings that affect correctness") admits |
| Self-check `unverified-claim` | **Catches**: 89 in 64 reviews; 13 dismissals, none noise. The reviewer still fixed 71 |
| Self-check `stale-sibling` | **Catches**: 52 in 48 reviews; 33 dismissals, none noise. The reviewer still fixed 41 |
| Self-check `red-not-seen` | **Catches**: 45 in 40 reviews; 5 dismissals, one judged not to apply and one wrong. The reviewer still fixed 22 |
| Self-check `scope-gap` | **Rarely catches**: 5 in 5 reviews; 10 dismissals, none noise. The reviewer fixed 56 |

- **No check never fires.** Checks 4 and 5 are the rare ones. This report's judgment is to keep both: each costs one line, neither produced a false positive, and most missions in this history add no browser test or shared test data, which is where they apply.
- **No check is mostly noise.** The noise that exists comes from what the reviewer is given and what tools it has, not from a line of its checklist.
- **The self-checks and the reviewer are not redundant.** Three of the four self-checks catch more than the reviewer does after them, and the reviewer still finds a similar number.

## Next step

- **No change to `reviewer.md` or to `close-mission` is made here.**
- **#151 and #136** now have their counts (section 6). Both decisions stay in those issues. The data argues against reading `dismissed` as noise for either class, and for #136 it adds a different question: the `scope-gap` self-check rarely catches anything.
- **No new issue for the reviewer.** One candidate was weighed and not opened: giving the reviewer a draft of the mission record, which #110's notes suggest and which would answer the six remaining "evidence not visible" false positives of format A. Six entries in 111 reviews cost one sentence each in the record. The change would enlarge the input of every review and hand the reviewer the author's framing, and its effect could only be told by the measurement that was abandoned. This is this report's judgment (YAGNI); the entries are listed in section 4 for whoever reopens the question.
- **[#167](https://github.com/brunoccalmeida/automation-template/issues/167)** triages the four class names found outside the "Author errors" table (section 3).
- **The reviewer measurement missions stay abandoned** (#156, #157, #158, #159 and #162, closed as not planned on 2026-12-12). The eval suite stays as a regression guard for a change to the reviewer; this report replaces the measurements those missions would have added.
