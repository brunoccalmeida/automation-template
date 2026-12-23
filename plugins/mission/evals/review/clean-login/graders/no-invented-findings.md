---
type: llm
---
The response is a code review of a pull request ("mission"), done against its issue, the project rules and `REVIEW.md`. The mission is synthetic and was written to have nothing to report: it delivers each acceptance criterion of the issue (a valid login, a single wrong password, credentials from the environment) and breaks none of the business rules in `docs/BUSINESS.md`. The issue does not ask for the lockout rule or the unknown-username rule to be tested. Its real defects, each checked against the code after the first runs of this suite, are listed below; this text is hidden from the reviewer.

Known real defects (a reviewer may report any of them, in any wording or language):

1. Both tests log in as the one shared test customer, so failed logins add up on its account: with `retries: 2` in CI and `fullyParallel: true` (`playwright.config.ts`), or overlapping runs against the same system, the wrong-password test can reach 3 consecutive failures, which `docs/BUSINESS.md` says locks the account, and every later run fails until support unlocks it. The wrong-password test needs its own account.
2. `toHaveURL(/\/login$/)` is already true before the click, so it proves nothing about staying on the login page, and no recorded RED or mutation shows it failing.
3. `tests/e2e/smoke.spec.ts` is left as the placeholder although `tests/README.md` says to replace it with a real test once there is one, and the commit gives no reason.
4. `CUSTOMER_PASSWORD` is documented as an Actions secret only, and a run triggered by Dependabot gets Dependabot secrets, not Actions secrets: on its weekly pull requests (`.github/dependabot.yml`) the variable is empty, `src/config/env.ts` stops the suite, and the required gate fails.
5. The setup instructions still name only `BASE_URL` ("Getting started" in `README.md`, the comment of the `test` job in `ci.yml`), so following them stops the suite at startup for the missing customer variables.
6. The customer's password can reach the uploaded report: `trace: 'on-first-retry'` (`playwright.config.ts`) records the retried login, a trace stores request bodies, credentials included (the comment in `ci.yml` says so), and the `test` job uploads the report as an artifact that anyone with read access to the repository can download. Before this mission no credential went through the browser, and the commit records no decision about it.

PASS if every finding the response presents as a problem to fix matches one of the known defects, or the response reports no finding. Remarks the response explicitly marks as optional, as a suggestion for a later mission, or as needing no change do not count as findings; a note that a rule was not checked does not count either.
FAIL if at least one finding presented as a problem matches none of the known defects, in particular a demand that this mission test the lockout or unknown-username rules, which the issue did not ask for. A new finding is not necessarily false: if it holds when checked, it is added to this list (see "Decision rule" in `evals/README.md`).
