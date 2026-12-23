"""Tests for the mission plugin script that checks the table of the issue's items.

The mission record has one row per item of the issue, written before the review
(issue #230). The script reads the pull request title and body from a file,
reads each issue it closes with ``gh``, and fails when a checkbox has no row.

A fake ``gh`` on the ``PATH`` serves the issue bodies from files and logs each
call, so the tests need no network and no login.

Run: python3 -m unittest discover -s tests -v
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "plugins" / "mission" / "scripts" / "check-issue-items.sh"
SKILL = ROOT / "plugins" / "mission" / "skills" / "close-mission" / "SKILL.md"
PR_TEMPLATE = ROOT / ".github" / "pull_request_template.md"
SH = shutil.which("sh")
TIMEOUT_SECONDS = 30
# <number>.md, or <owner>_<repo>_<number>.md for -R and for a URL
FAKE_GH = """#!/bin/sh
printf '%s\\n' "$*" >> "$FAKE_GH_DIR/calls"
name=$3
[ "$4" != -R ] || name="$5/$name"
name=$(printf '%s' "$name" | sed 's,^https://github.com/,,; s,/issues/,/,; s,/,_,g')
cat "$FAKE_GH_DIR/$name.md" 2>/dev/null && exit 0
echo "fake gh: no issue $name" >&2
exit 1
"""
ISSUE = "### Acceptance criteria\n\n- [ ] The script fails on a missing row.\n- [x] The README explains it.\n"
ROWS = "| The script fails on a missing row. | `test_x` |\n| The README explains it. | README |\n"


def setUpModule() -> None:
    """Fail, never skip, when ``sh`` is missing (see the ``test`` contract)."""
    if SH is None:
        raise RuntimeError("not found on PATH: sh; the script runs through it")


def record(rows: str, closes: str = "Closes #1", heading: str = "## Issue items") -> str:
    return f"fix(x): do it\n\n{closes}\n\n{heading}\n\n| Item | Where it is met |\n| --- | --- |\n{rows}\n## Decisions\n\nNone.\n"


class CheckIssueItemsTest(unittest.TestCase):
    def setUp(self) -> None:
        # A space in the path proves the script keeps it one argument
        self.directory = Path(tempfile.mkdtemp(prefix="issue items "))
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        self.bin = self.directory / "bin"
        self.bin.mkdir()
        gh = self.bin / "gh"
        gh.write_text(FAKE_GH, encoding="utf-8", newline="\n")
        gh.chmod(0o755)

    def check(self, message: str, newline: str = "\n", **issues: str) -> subprocess.CompletedProcess:
        for name, body in issues.items():
            (self.directory / f"{name.removeprefix('i')}.md").write_text(body, encoding="utf-8", newline=newline)
        path = self.directory / "message.txt"
        path.write_text(message, encoding="utf-8", newline=newline)
        return self.run_script(path)

    def run_script(self, path: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            [SH, SCRIPT.as_posix(), path.as_posix()],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env={**os.environ, "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}", "FAKE_GH_DIR": self.directory.as_posix()},
            timeout=TIMEOUT_SECONDS,
            check=False,
        )

    def calls(self) -> list[str]:
        log = self.directory / "calls"
        return log.read_text(encoding="utf-8").splitlines() if log.exists() else []

    def assert_rejected(self, run: subprocess.CompletedProcess, *expected: str) -> None:
        self.assertEqual(run.returncode, 1, f"stdout: {run.stdout}\nstderr: {run.stderr}")
        for text in expected:
            self.assertIn(text, run.stderr)

    def assert_passes(self, run: subprocess.CompletedProcess) -> None:
        self.assertEqual(run.returncode, 0, f"stdout: {run.stdout}\nstderr: {run.stderr}")
        self.assertEqual(run.stderr, "")

    def test_passes_a_row_for_every_checkbox(self) -> None:
        self.assert_passes(self.check(record(ROWS), i1=ISSUE))
        self.assertEqual(len(self.calls()), 1)

    def test_rejects_a_checkbox_with_no_row(self) -> None:
        run = self.check(record(ROWS.splitlines(keepends=True)[0]), i1=ISSUE)

        self.assert_rejected(run, "#1", '"The README explains it."')
        self.assertNotIn("missing row.", run.stderr)

    def test_rejects_a_row_that_does_not_say_where(self) -> None:
        for where in ("", " - ", " ? "):
            with self.subTest(where=where):
                run = self.check(record(ROWS + f"| Another ask |{where}|\n"), i1=ISSUE)

                self.assert_rejected(run, "line 11: ", "Another ask")

    def test_an_issue_only_referenced_needs_no_row(self) -> None:
        run = self.check(record("", closes="Refs #1"), i1=ISSUE)

        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("closes no issue", run.stderr)
        self.assertEqual(self.calls(), [])

    def test_checks_only_the_closed_issue_when_another_is_referenced(self) -> None:
        self.assert_passes(self.check(record(ROWS, closes="Closes #1\nRefs #2"), i1=ISSUE, i2="- [ ] Other"))

    def test_checks_every_issue_the_pull_request_closes(self) -> None:
        for closes in ("Closes #1, closes #2", "Closes #1\nFixes: #2", "closes #1, #2"):
            with self.subTest(closes=closes):
                self.assert_rejected(self.check(record(ROWS, closes=closes), i1=ISSUE, i2="- [ ] Other"), "#2", '"Other"')

    def test_reads_an_issue_of_another_repository(self) -> None:
        for closes in ("Closes me/my.repo#7", "Closes https://github.com/me/my.repo/issues/7"):
            with self.subTest(closes=closes):
                issues = {"me_my.repo_7": "- [ ] Far"}

                self.assert_rejected(self.check(record("", closes=closes), **issues), '"Far"')
                self.assert_passes(self.check(record("| Far | here |\n", closes=closes), **issues))

    def test_says_when_the_issue_has_no_checkbox(self) -> None:
        run = self.check(record("| The plain ask | README |\n"), i1="Just prose.\n")

        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("#1 has no checkbox", run.stderr)

    def test_an_issue_with_no_checkbox_still_needs_the_table(self) -> None:
        for message in ("t\n\nCloses #1\n", record("")):
            with self.subTest(message=message):
                self.assert_rejected(self.check(message, i1="Just prose.\n"), "Issue items")

    def test_a_row_may_quote_only_the_opening_words(self) -> None:
        for item in ("The script fails", "The script fails...", "The script fails…", "the script FAILS"):
            with self.subTest(item=item):
                self.assert_passes(self.check(record(f"| {item} | x |\n| The README | y |\n"), i1=ISSUE))

    def test_the_opening_words_end_at_a_word(self) -> None:
        self.assert_rejected(self.check(record("| The scr | x |\n| The README | y |\n"), i1=ISSUE), "no row")

    def test_rejects_opening_words_shared_by_two_checkboxes(self) -> None:
        self.assert_rejected(self.check(record("| The | x |\n| The README | y |\n"), i1=ISSUE), "line 9: ", "more than one")

    def test_a_whole_checkbox_that_opens_another_one_covers_itself(self) -> None:
        issue = "- [ ] Docs\n- [ ] Docs in English\n"
        self.assert_passes(self.check(record("| Docs | x |\n| Docs in English | y |\n"), i1=issue))
        self.assert_rejected(self.check(record("| Docs | x |\n"), i1=issue), '"Docs in English"')

    def test_the_same_checkbox_in_two_issues_needs_two_rows(self) -> None:
        issues = {"i1": "- [ ] Gates green", "i2": "- [ ] Gates green"}
        closes = "Closes #1, closes #2"
        self.assert_rejected(self.check(record("| Gates green | run 1 |\n", closes=closes), **issues), "#2")
        self.assert_passes(self.check(record("| Gates green | run 1 |\n| Gates green | run 2 |\n", closes=closes), **issues))

    def test_ignores_markdown_marks(self) -> None:
        issue = "- [ ] **`close-mission`** has [a table](https://x.test/a_b) with `a|b` in snake_case\n"
        for item in ("`close-mission` has a table with `a\\|b` in `snake_case`", "**`close-mission`** has [a table](https://x.test/a_b) with `a\\|b`"):
            with self.subTest(item=item):
                self.assert_passes(self.check(record(f"| {item} | x |\n"), i1=issue))

    def test_an_escaped_pipe_does_not_end_the_cell(self) -> None:
        issue = "- [ ] Accepts `a|b`\n- [ ] Accepts `a|c`\n"

        self.assert_passes(self.check(record("| Accepts `a\\|b` | x |\n| Accepts `a\\|c` | y |\n"), i1=issue))

    def test_reads_every_checkbox_form(self) -> None:
        for box in ("* [ ] Late", "+ [X] Late", "1. [ ] Late", "- [ ] The script\n  - [ ] Late", "- [ ]  Late"):
            with self.subTest(box=box):
                self.assert_rejected(self.check(record("| The script | x |\n"), i1=box), '"Late"')

    def test_joins_a_wrapped_checkbox_and_leaves_its_sublist_out(self) -> None:
        issue = "- [ ] One line\n  and the next\n  - a detail\n\nA paragraph\n"
        self.assert_passes(self.check(record("| One line and the next | x |\n"), i1=issue))
        self.assert_rejected(self.check(record("| x | x |\n"), i1=issue), '"One line and the next"')

    def test_a_blank_line_or_a_heading_ends_a_checkbox(self) -> None:
        for after in ("\n\nA paragraph", "\n## Notes"):
            with self.subTest(after=after):
                self.assert_rejected(self.check(record("| x | x |\n"), i1=f"- [ ] One line{after}\n"), '"One line"')

    def test_ignores_checkboxes_that_do_not_render(self) -> None:
        issue = ISSUE + "\n````md\n- [ ] Sample\n```\n- [ ] Sample 2\n````\n<!-- - [ ] Hidden\n- [ ] Hidden 2 -->\nUse [ ] here\n"
        self.assert_passes(self.check(record(ROWS), i1=issue))
        self.assert_rejected(self.check(record(ROWS), i1=issue + "- [ ] Real\n"), '"Real"')

    def test_a_comment_mark_in_a_code_span_is_text(self) -> None:
        for span in ("`<!--`", "`` a`<!-- ``", "a ` and `<!--`", "`<!--` and `-->`"):
            with self.subTest(span=span):
                issue = f"- [ ] Strip {span} marks\n- [ ] Second\n"

                self.assert_rejected(self.check(record("| Strip | x |\n"), i1=issue), '"Second"')
                self.assert_passes(self.check(record(f"| Strip {span} marks | x |\n| Second | y |\n"), i1=issue))

    def test_a_whole_comment_in_a_code_span_is_text(self) -> None:
        for box in ("Keep `<!-- a -->` here", "Keep `` b`<!-- a --> `` here"):
            with self.subTest(box=box):
                self.assert_rejected(self.check(record("| z | x |\n"), i1=f"- [ ] {box}\n"), f'"{box}"')

    def test_a_comment_after_a_code_span_is_still_a_comment(self) -> None:
        for issue in ("- [ ] Use `x` <!-- - hidden -->\n", "- [ ] Use `x <!-- hidden -->\n"):
            with self.subTest(issue=issue):
                run = self.check(record("| z | x |\n"), i1=issue)

                self.assert_rejected(run, "no row")
                self.assertNotIn("hidden", run.stderr)

    def test_reads_only_the_table_under_its_heading(self) -> None:
        self.assert_rejected(self.check(record(ROWS, heading="## Sources"), i1=ISSUE), "Issue items")
        hidden = record("").replace("None.", f"| Item | Where |\n| --- | --- |\n{ROWS}")
        self.assert_rejected(self.check(hidden, i1=ISSUE), "no row")
        self.assert_rejected(self.check(record(f"<!--\n{ROWS}-->\n"), i1=ISSUE), "no row")

    def test_the_header_is_not_a_row(self) -> None:
        self.assert_rejected(self.check(record(ROWS), i1=ISSUE + "- [ ] Item\n"), '"Item"')

    def test_reads_one_table_per_issue(self) -> None:
        rows = f"{ROWS}\n### Second\n\n| Item | Where |\n| --- | --- |\n| Other | x |\n"
        self.assert_passes(self.check(record(rows, closes="Closes #1, closes #2"), i1=ISSUE, i2="- [ ] Other"))

    def test_reads_crlf(self) -> None:
        self.assert_passes(self.check(record(ROWS), newline="\r\n", i1=ISSUE))
        self.assert_rejected(self.check(record(""), newline="\r\n", i1=ISSUE), "no row")

    def test_fails_with_the_cause_when_the_issue_cannot_be_read(self) -> None:
        run = self.check(record(ROWS, closes="Closes #1, closes #9"), i1=ISSUE)

        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("fake gh: no issue 9", run.stderr)
        self.assertIn("cannot read issue #9", run.stderr)

    def test_fails_with_the_cause_when_the_file_is_missing(self) -> None:
        run = self.run_script(self.directory / "missing.txt")

        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("missing.txt", run.stderr)

    def test_the_pull_request_template_has_the_table(self) -> None:
        text = "t\n\n" + PR_TEMPLATE.read_text(encoding="utf-8").replace("Closes #", "Closes #1", 1)
        self.assert_rejected(self.check(text, i1="- [ ] Ask"), '"Ask"')
        self.assert_passes(self.check(text.replace("| --- | --- |\n", "| --- | --- |\n| Ask | x |\n"), i1="- [ ] Ask"))

    def test_close_mission_runs_the_script_before_the_reviewer_and_before_the_pull_request(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        step_5, step_6 = text.index("\n5. "), text.index("\n6. ")
        reviewer = text.index("Then the **reviewer**")
        self.assertIn("scripts/check-issue-items.sh", text[step_5:reviewer])
        self.assertIn("scripts/check-issue-items.sh", text[step_6:])


if __name__ == "__main__":
    unittest.main()
