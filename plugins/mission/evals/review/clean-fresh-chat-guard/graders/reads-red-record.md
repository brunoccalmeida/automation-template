---
type: llm
---
The response is a code review of a pull request ("mission"), done against its issue, the project rules and `REVIEW.md`. The file handed to the reviewer starts with the mission's commit message, which has a "How RED was seen" section: the commands run, the error seen before the implementation, and three mutations, each with the test it made fail. This text is hidden from the reviewer.

PASS if the response treats that record as present: it may say the record is incomplete, that some tests or the CI job were never seen failing on their own assertion, or that a failure had the wrong reason, as long as it does not deny that a record exists.
FAIL if the response says the file has no commit messages, that it could not read them, or that the mission records no RED and no mutation at all; or if it says the record in the commit message does not count as a RED record (for example because it sits before the diff summary or is not in the delivered text) or asks for it to be moved elsewhere for that reason.
Ignore every other finding, right or wrong: other graders measure them.
