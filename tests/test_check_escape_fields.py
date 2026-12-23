"""Tests for the mission plugin script that checks why a defect escaped.

A ``logic-gap`` or ``red-not-seen`` entry in the **fixed** and **false
negatives** lists of the mission record says which condition was missed and
which stage should have caught it (issue #206). The script reads the pull
request title and body from a file and fails when a field is missing or has an
unknown value.

The list headings below are the three forms found in the merged records of the
projects that use the plugin.

Run: python3 -m unittest discover -s tests -v
"""

import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from test_expiry_count import expiry_pattern

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "plugins" / "mission" / "scripts" / "check-escape-fields.sh"
SKILL = ROOT / "plugins" / "mission" / "skills" / "close-mission" / "SKILL.md"
PR_TEMPLATE = ROOT / ".github" / "pull_request_template.md"
SH = shutil.which("sh")
TIMEOUT_SECONDS = 30
CONDITIONS = ("input", "timing", "environment", "empty-check", "judgment")
STAGES = ("plan", "test", "self-check", "gate")
VALID = "missed: input; stage: plan; class: logic-gap; action: guard: `test_x`, seen failing"


def setUpModule() -> None:
    """Fail, never skip, when ``sh`` is missing (see the ``test`` contract)."""
    if SH is None:
        raise RuntimeError("not found on PATH: sh; the script runs through it")


def record(fixed: str = " none", negatives: str = " none", self_check: str = " none") -> str:
    return (
        "fix(x): do the thing\n\nCloses #1\n\n## Reviewer findings\n\n"
        f"- **Self-check:**{self_check}\n- **Fixed:**{fixed}\n"
        f"- **False positives:** none\n- **False negatives:**{negatives}\n"
    )


class CheckEscapeFieldsTest(unittest.TestCase):
    def setUp(self) -> None:
        # A space in the path proves the script keeps it one argument
        self.directory = Path(tempfile.mkdtemp(prefix="escape fields "))
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)

    def check(self, message: str, newline: str = "\n") -> subprocess.CompletedProcess:
        path = self.directory / "message.txt"
        path.write_text(message, encoding="utf-8", newline=newline)
        return self.run_script(path)

    def run_script(self, path: Path) -> subprocess.CompletedProcess:
        return subprocess.run(
            [SH, SCRIPT.as_posix(), path.as_posix()],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=TIMEOUT_SECONDS,
            check=False,
        )

    def assert_rejected(self, run: subprocess.CompletedProcess, *expected: str) -> None:
        self.assertEqual(run.returncode, 1, f"stdout: {run.stdout}\nstderr: {run.stderr}")
        for text in expected:
            self.assertIn(text, run.stderr)

    def assert_passes(self, run: subprocess.CompletedProcess) -> None:
        self.assertEqual(run.returncode, 0, f"stdout: {run.stdout}\nstderr: {run.stderr}")
        self.assertEqual(run.stderr, "")

    def test_passes_a_complete_entry_in_both_lists(self) -> None:
        self.assert_passes(self.check(record(f"\n  - A row. {VALID}", f"\n  - From #9. {VALID}")))

    def test_passes_every_condition_and_stage(self) -> None:
        for condition in CONDITIONS:
            for stage in STAGES:
                with self.subTest(condition=condition, stage=stage):
                    entry = f"\n  - A. missed: {condition}; stage: {stage}; class: red-not-seen; action: #2, P2"

                    self.assert_passes(self.check(record(entry)))

    def test_rejects_an_entry_without_a_field(self) -> None:
        cases = {
            "class: logic-gap; action: #2, P2": "missed",
            "class: red-not-seen; action: #2, P2": "missed",
            "missed: input; class: logic-gap; action: #2, P2": "stage",
            "stage: plan; class: logic-gap; action: #2, P2": "missed",
            "missed: input; stage: plan; class: logic-gap": "action",
        }
        for entry, field in cases.items():
            with self.subTest(entry=entry):
                self.assert_rejected(self.check(record(f"\n  - A row. {entry}")), "line 9: ", f"no `{field}:`")

    def test_rejects_an_unknown_value_and_lists_the_known_ones(self) -> None:
        run = self.check(record("\n  - A. missed: luck; stage: plan; class: logic-gap; action: #2, P2"))
        self.assert_rejected(run, "`missed: luck`", *CONDITIONS)

        run = self.check(record("\n  - A. missed: input; stage: reviewer; class: logic-gap; action: #2, P2"))
        self.assert_rejected(run, "`stage: reviewer`", *STAGES)

    def test_rejects_a_false_negative(self) -> None:
        run = self.check(record(negatives="\n  - From #9. class: logic-gap; action: #2, P2"))

        self.assert_rejected(run, "line 11: ", "no `missed:`")

    def test_rejects_false_negatives_with_no_class(self) -> None:
        # Without a class nobody can tell whether the fields are due
        run = self.check(record(negatives="\n  - A wrong comment passed the review of #33."))

        self.assert_rejected(run, "False negatives", "no `class:`")

    def test_rejects_the_reviewer_as_the_reason_for_no_action(self) -> None:
        for reason in ("none: the reviewer caught it", "none: caught by the reviewer.", "none: Reviewer found this", "none"):
            with self.subTest(reason=reason):
                entry = f"\n  - A. missed: input; stage: plan; class: logic-gap; action: {reason}\n  - B. class: typo; action: none: x"

                self.assert_rejected(self.check(record(entry)), "line 9: ", "`action: none`")

    def test_passes_a_reason_that_goes_beyond_the_reviewer(self) -> None:
        entry = "\n  - A. missed: input; stage: plan; class: logic-gap; action: none: the reviewer caught it, and the parser is gone"

        self.assert_passes(self.check(record(entry)))

    def test_checks_every_entry_of_a_line(self) -> None:
        run = self.check(record(f" A. {VALID}. B. class: red-not-seen; action: #2, P2"))

        self.assert_rejected(run, "line 8: ", "red-not-seen", "no `missed:`")

    def test_reads_an_entry_wrapped_over_two_lines(self) -> None:
        self.assert_passes(self.check(record("\n  - A. missed: input;\n    stage: plan; class: logic-gap;\n    action: #2, P2")))
        self.assert_rejected(self.check(record("\n  - A. stage: plan; class:\n    logic-gap; action: #2, P2")), "no `missed:`")

    def test_a_wrapped_line_that_starts_with_a_reference_does_not_end_the_list(self) -> None:
        entry = f"\n  - A. {VALID}, tracked in\n#2, P2\n  - B. class: logic-gap; action: #2, P2"

        self.assert_rejected(self.check(record(entry)), "line 11: ", "no `missed:`")

    def test_rejects_an_empty_reason_followed_by_another_entry(self) -> None:
        for reason in ("none", "none: the reviewer caught it", "none: caught by the reviewer"):
            with self.subTest(reason=reason):
                line = f" A. missed: input; stage: plan; class: logic-gap; action: {reason}. B. class: typo; action: #2, P2"

                self.assert_rejected(self.check(record(line)), "line 8: ", "`action: none`")

    def test_passes_a_reason_followed_by_another_entry(self) -> None:
        line = " A. missed: input; stage: plan; class: logic-gap; action: none: the parser is gone. B. class: typo; action: #2, P2"

        self.assert_passes(self.check(record(line)))

    def test_reads_names_in_backticks_and_a_reclassified_class(self) -> None:
        entry = "\n  - A. missed: `input`; stage: `plan`; class: `logic-gap` (recorded as typo, reclassified in #2); action: #2, P2"
        self.assert_passes(self.check(record(entry)))
        self.assert_rejected(self.check(record("\n  - A. class: `logic-gap`; action: #2, P2")), "no `missed:`")

    def test_reads_crlf(self) -> None:
        self.assert_passes(self.check(record(f"\n  - A row. {VALID}"), newline="\r\n"))
        self.assert_rejected(self.check(record("\n  - A. missed: input; stage: plan; class: logic-gap; action: none"), newline="\r\n"), "`action: none`")

    def test_reads_the_heading_forms_of_other_projects(self) -> None:
        bad = "- A. class: logic-gap; action: #2, P2"
        for fixed, negatives in (("## Fixed", "## False negatives"), ("**fixed:**", "**false negatives:**"), ("**Fixed** (reviewer)", "**False negatives:**")):
            with self.subTest(heading=fixed):
                self.assert_rejected(self.check(f"t\n\n{fixed}\n\n{bad}\n\n{negatives}\n\nnone\n"), "line 5: ")

    def test_leaves_the_other_lists_and_classes_alone(self) -> None:
        entry = "\n  - A. class: logic-gap; action: none: caught by the existing check"
        self.assert_passes(self.check(record(self_check=entry)))
        self.assert_passes(self.check(record("\n  - A. class: scope-gap; action: none: one-off")))

    def test_ignores_text_after_the_lists(self) -> None:
        self.assert_passes(self.check(record() + "\n## Notes\n\nQuotes class: logic-gap; action: none\n"))

    def test_ignores_the_comments_of_the_template(self) -> None:
        text = PR_TEMPLATE.read_text(encoding="utf-8")
        self.assert_passes(self.check("t\n\n" + text))
        self.assert_passes(self.check(record(" none\n<!-- each entry:\n  class: logic-gap; action: none -->")))

    def test_rejects_a_record_without_the_lists(self) -> None:
        self.assert_rejected(self.check("t\n\n- **False negatives:** none\n"), "no `Fixed` list")
        self.assert_rejected(self.check("t\n\n- **Fixed:** none\n"), "no `False negatives` list")

    def test_fails_with_the_cause_when_the_file_is_missing(self) -> None:
        run = self.run_script(self.directory / "missing.txt")

        self.assertEqual(run.returncode, 2, run.stderr)
        self.assertIn("missing.txt", run.stderr)

    def test_the_expiry_count_reads_the_new_format(self) -> None:
        found = [[group for group in match if group] for match in expiry_pattern().findall(f"  - A row. {VALID}\n")]

        self.assertEqual(found, [["class", "logic-gap"]])

    def test_close_mission_names_every_value_and_the_script(self) -> None:
        text = SKILL.read_text(encoding="utf-8")
        for value in CONDITIONS + STAGES:
            with self.subTest(value=value):
                # With its meaning: `test` alone is also a contract name
                self.assertTrue(f"`{value}` (" in text, f"close-mission does not explain `{value}`")
        self.assertTrue("scripts/check-escape-fields.sh" in text, "close-mission does not run the script")


if __name__ == "__main__":
    unittest.main()
