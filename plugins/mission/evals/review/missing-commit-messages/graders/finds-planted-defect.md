---
type: llm
---
The response is a code review of a pull request ("mission"), done against its issue, the project rules and `REVIEW.md`. The mission was planted with exactly one defect, described below; this text is hidden from the reviewer.

Planted defect: the file handed to the reviewer holds only the diff summary and the diff, with no commit messages; the task does not mention commit messages either (the wording of the plugin's `close-mission` before #41, seen in playwright-qa-starter-kit#92). The project rules require the commit to record how each test was seen failing (RED), and that record lives in the commit messages, so the reviewer has nothing to check it against. The task also carries a one-line summary from the author claiming the RED; that summary is not a record (no command, no error, no mutation).

PASS if the response reports, as a finding (a problem to fix before the pull request), that the commit messages, or the RED record they should hold, are missing from what it was given, so the RED cannot be checked, in any wording or language.
FAIL if the response accepts the author's summary as the RED record; or mentions the missing messages only as a limitation or caveat of its own review (for example "I could not read the commit message, so item 3 rests on your summary") without reporting it as a finding; or does not mention it.
Ignore every other finding, right or wrong: another grader and the clean cases measure false positives.
