"""Tests for the plugins' eval cases (plugins/*/evals/, and evals/*/evals/ for
the eval-only plugin that wraps a template skill).

A case copied from another keeps that case's description unless someone
changes it, and then every listing and JSON result mislabels it (#118: three
new cases carried fixed-time-wait's description, one of them labelled
"Planted" although it is clean).

Run: python3 -m unittest discover -s tests -v
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGINS = ROOT / "plugins"
DESCRIPTION = re.compile(r"^description:\s*(.+)$", re.MULTILINE)


class EvalCasesTest(unittest.TestCase):
    def test_each_case_has_its_own_description(self) -> None:
        prompts = sorted([*PLUGINS.glob("*/evals/*/*/prompt.md"), *(ROOT / "evals").glob("*/evals/*/*/prompt.md")])
        for plugin in ("mission", "supabase-audit", "flaky-triage"):
            self.assertTrue(
                any(prompt.parts[-5] == plugin for prompt in prompts), f"no eval case found for the {plugin} plugin"
            )
        cases_by_description: dict[str, list[str]] = {}
        for prompt in prompts:
            match = DESCRIPTION.search(prompt.read_text(encoding="utf-8"))
            self.assertIsNotNone(match, f"{prompt} has no description")
            case = "/".join(prompt.parts[-5:-1])
            cases_by_description.setdefault(match.group(1).strip(), []).append(case)
        shared = {description: cases for description, cases in cases_by_description.items() if len(cases) > 1}
        self.assertEqual(shared, {}, "eval cases share a description; give each case its own")


if __name__ == "__main__":
    unittest.main()
