"""Tests for the pattern of the expiry count in ``close-mission`` step 6.

The count runs ``gh pr list ... --jq '... scan("<pattern>") ...'`` over the
bodies of merged pull requests and groups each ``class:`` and ``dismissed:``
entry by the name after it. A name the pattern misses drops out of the count
that decides whether a guard expires: the retrospective of issue #166
(section 6) found it missed class names written in backticks after the colon
(issue #151).

No ``jq`` is installed where the suite runs, and the query reads live pull
requests, so the test takes the pattern from the skill and runs it with
Python's ``re``. The pattern uses only literals, alternation, an optional
character and a character class, which ``re`` and the Go ``regexp`` behind
``gh --jq`` read the same way.

Run: python3 -m unittest discover -s tests -v
"""

import re
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "plugins" / "mission" / "skills" / "close-mission" / "SKILL.md"


def expiry_pattern() -> re.Pattern:
    text = SKILL.read_text(encoding="utf-8")
    found = re.findall(r'scan\("([^"]+)"\)', text)
    if len(found) != 1:
        raise AssertionError(f"expected one scan(...) in {SKILL}, found {len(found)}: {found}")
    return re.compile(found[0])


class ExpiryPatternTest(unittest.TestCase):
    def counted(self, body: str) -> list:
        return [" ".join(match) for match in expiry_pattern().findall(body)]

    def test_counts_plain_names(self) -> None:
        body = "- Fixed a row. class: stale-sibling; action: none: one-off\n- dismissed: scope-gap: why\n"

        self.assertEqual(self.counted(body), ["class stale-sibling", "dismissed scope-gap"])

    def test_counts_names_in_backticks(self) -> None:
        # The form of nextjs#117, which the old pattern dropped
        body = "- Fixed a row. class: `stale-sibling`; action: none\n- dismissed: `scope-gap`: why\n"

        self.assertEqual(self.counted(body), ["class stale-sibling", "dismissed scope-gap"])

    def test_ignores_the_words_without_a_colon(self) -> None:
        body = "The class of this error is new, and nothing was dismissed here.\n"

        self.assertEqual(self.counted(body), [])


if __name__ == "__main__":
    unittest.main()
