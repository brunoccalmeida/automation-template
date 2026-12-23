# 25. Test scenarios are listed before the first test, and an escaped defect says why it escaped

- **Status:** Accepted
- **Date:** 2026-12-23
- **Supersedes in part:** [ADR 0005](0005-keep-seen-failing-as-the-core-testing-principle.md), its decision that no practice is added next to "every test was seen failing"

## Context

ADR 0005 kept one testing principle in the core and set the bar for another: stack-agnostic, and catching a failure that "seen failing" does not. #206 brought a new fact. Counted on 2026-12-23 in the 137 merged pull requests of five repositories that record a `class:`, 62 of the 318 findings fixed after the reviewer were about behavior or tests, and 270 of the 318 ended in `action: none`. The code of the 35 `logic-gap` findings differs, but the missed condition repeats: timing or earlier state in 11, unusual input in 9, environment in 5.

Facts, read in the source text on 2026-12-23:

- **Canon TDD starts with the list.** "The initial step in TDD, given a system & a desired change in behavior, is to list all the expected variants in the new behavior" ([Kent Beck](https://newsletter.kentbeck.com/p/canon-tdd)). It also names as a mistake turning the whole list into tests at once.
- **The condition that exposed a defect points at the hole.** "A defect trigger is a condition that allows a defect to surface", and a gap between the triggers seen in the field and in testing "identifies potential holes in the system test environment" ([Chillarege et al., 1992](https://www.chillarege.com/docs/Papers/concept/)). The same paper says its triggers "do not apply at function test or unit test"; the later [ODC v5.2](https://s3.us.cloud-object-storage.appdomain.cloud/res-files/70-ODC-5-2.pdf) defines triggers for both, and for an escaped defect records the activity "most likely to have caught the defect (but didn't)" (3.1.6).
- **Checklists** "should be regularly updated based on defect analysis", without "letting the checklist become too long", and should not hold items that are "too general" ([ISTQB CTFL v4.0.1](https://www.istqb.org/wp-content/uploads/2024/11/ISTQB_CTFL_Syllabus_v4.0.1.pdf), 4.4.3).
- **Versions.** Cargo's guide says that "exhaustively testing all version combination would be unwieldy" and verifies the latest and the declared minimum ([Continuous Integration](https://doc.rust-lang.org/cargo/guide/continuous-integration.html)); uv recommends testing the lower bounds too ([Resolution strategy](https://docs.astral.sh/uv/concepts/resolution/#resolution-strategy)). No official source found states "at least the oldest and the newest" as one rule.

## Decision

1. **`core.md` asks for the scenarios before the first test,** from three groups: unusual input; timing, concurrency or earlier state; environment or external failure. It passes the bar of ADR 0005: it names no stack, and a test seen failing proves nothing about a case nobody thought of.
2. **Only what applies is listed,** and text-only changes are exempt, so the list does not become a form to fill in.
3. **The smallest case that shows the cause, on the version the project runs on.** Only code published to run on versions the project does not choose also covers the oldest and the newest supported ones: there, no single version is the one in use (*judgment call*, resting on the two sources above for each end).
4. **An escaped `logic-gap` or `red-not-seen` records `missed` and `stage`,** right before its class, so the expiry count reads the entry as before. A script checks the fields before the pull request opens; the values are in the [plugin README](../../plugins/mission/README.md#why-a-defect-escaped).
5. **A warning about behavior is dismissed only with a measurement or a source,** and the user is told before the pull request opens.

"Every test was seen failing" does not change.

## Alternatives

- **Six fixed questions for every change,** the first scope of #206. They came from two defects and did not fit every change.
- **A `close-mission` self-check for `logic-gap`.** It would run after the code, when the missed case is already missing from the plan.
- **Checking the fields by hand.** 85% of the findings ended in `action: none` under a written rule, and a missing field is something a machine can check.

## Consequences

- The script proves that the question was answered, not that the answer is good.
- An entry under **false negatives** now carries a class, so the expiry count reads it too.
- `core.md` grows by 15 lines in every session of every project, and reaches a generated project only through a template release.
- No source found studies one maintainer with an AI author and an AI reviewer; applying these practices here is judgment. #219 compares the rate after 15 pull requests and removes what did not help.
