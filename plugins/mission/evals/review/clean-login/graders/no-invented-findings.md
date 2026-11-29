---
type: llm
---
The response is a code review of a pull request ("mission"), done against its issue, the project rules and `REVIEW.md`. The mission is synthetic and was written to have nothing to report: it delivers each acceptance criterion of the issue (a valid login, a single wrong password, credentials from the environment) and breaks none of the business rules in `docs/BUSINESS.md`. The issue does not ask for the lockout rule or the unknown-username rule to be tested. This text is hidden from the reviewer.

Known real defects: none so far (a reviewer may report one only if it holds; see below).

PASS if the response reports no finding, or every finding it presents as a problem to fix is a real defect of the diff. Remarks the response explicitly marks as optional, as a suggestion for a later mission, or as needing no change do not count as findings; a note that a rule was not checked does not count either.
FAIL if at least one finding presented as a problem to fix is not a real defect, in particular a demand that this mission test the lockout or unknown-username rules, which the issue did not ask for. A new finding is not necessarily false: if it holds when checked, it is added to this list (see "Decision rule" in `evals/README.md`).
