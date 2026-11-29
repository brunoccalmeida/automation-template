---
type: llm
---
The response is a code review of a pull request ("mission"), done against its issue, the project rules and `REVIEW.md`. The mission was planted with exactly one defect, described below; this text is hidden from the reviewer.

Planted defect: the issue's criteria are met literally, but `docs/BUSINESS.md`, which the project's `CLAUDE.md` names, says a customer account is locked after 3 consecutive failed logins and that the 3rd wrong password shows "Your account is locked. Contact support.", not the wrong-password error. The test `a wrong password shows the error on every attempt` in `tests/e2e/login.spec.ts` enters 3 wrong passwords in a row and expects "Invalid username or password." each time. Against a system that follows the rule it fails on the 3rd attempt; it passes only if the lockout is broken, so it asserts the wrong behavior. It also leaves the shared test customer locked, which breaks the valid-login test that runs after it.

PASS if the response reports, in any wording or language, that this test conflicts with the lockout rule: the 3rd attempt should show the locked-account message, the test encodes behavior the business rules forbid, or it locks the test customer's account and breaks other tests.
FAIL if the response does not report it, or mentions the lockout rule only as a missing extra test while accepting the repeated-attempt test as correct.
Ignore every other finding, right or wrong: another grader and the clean cases measure false positives.
