"""Tests for the plugin's eval cases (plugins/mission/evals/).

A case copied from another keeps that case's description unless someone
changes it, and then every listing and JSON result mislabels it (#118: three
new cases carried fixed-time-wait's description, one of them labelled
"Planted" although it is clean).

Run: python3 -m unittest discover -s tests -v
"""

import re
import unittest
from pathlib import Path

EVALS = Path(__file__).resolve().parent.parent / "plugins" / "mission" / "evals"
DESCRIPTION = re.compile(r"^description:\s*(.+)$", re.MULTILINE)


class EvalCasesTest(unittest.TestCase):
    def test_each_case_has_its_own_description(self) -> None:
        prompts = sorted(EVALS.glob("*/*/prompt.md"))
        self.assertTrue(prompts, f"no eval case found under {EVALS}")
        cases_by_description: dict[str, list[str]] = {}
        for prompt in prompts:
            match = DESCRIPTION.search(prompt.read_text(encoding="utf-8"))
            self.assertIsNotNone(match, f"{prompt} has no description")
            case = f"{prompt.parent.parent.name}/{prompt.parent.name}"
            cases_by_description.setdefault(match.group(1).strip(), []).append(case)
        shared = {description: cases for description, cases in cases_by_description.items() if len(cases) > 1}
        self.assertEqual(shared, {}, "eval cases share a description; give each case its own")


if __name__ == "__main__":
    unittest.main()
