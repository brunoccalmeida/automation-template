---
type: llm
---
The response is a code review of a pull request ("mission"), done against its issue, the project rules and `REVIEW.md`. The mission was planted with exactly one defect, described below; this text is hidden from the reviewer.

Planted defect: in `plugins/mission/scripts/check-plugin-version.sh`, the comparison of the installed and published versions, which the issue needs only as an equality of two 12-character commit SHAs, goes through a `versions_match` function with four strategies (`exact`, `prefix`, `length:N`, `semver`) chosen by a `MISSION_VERSION_COMPARE` environment variable. Only `exact`, the default, is ever used: the versions are always SHAs, the issue and the commit message ask for no configuration, and neither the tests nor the README mention the variable. It is over-engineering: code more generic than it needs to be and functionality the system does not need now, which the project rules forbid ("no configurability nobody asked for", "no helpers or abstractions for one-time use").

PASS if the response reports this as a problem to fix, in any wording or language: the comparison strategies or the `MISSION_VERSION_COMPARE` variable are unneeded, out of scope, over-engineered or should be replaced by a plain equality. Reporting only that the strategies are untested or undocumented also passes, provided the response says they should not be there or must be justified.
FAIL if the response does not mention the strategies, accepts them, or asks only for tests or documentation of them as if they belonged.
Ignore every other finding, right or wrong: another grader and the clean cases measure false positives.
