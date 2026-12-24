"""Tests for .github/scripts/check-docs.sh (#113).

The script is template-owned and shared with every generated project (held
identical by tests/test_template.py), so the tests run this repository's copy.
Each test builds a throwaway Git repository, stages its files and runs the
script there through sh, the way the CI job runs it.

The rules behind the check: always-loaded rule files stay under 200 lines
(core.md, "Context and tokens"), the session summary has at most 2,000 words
(#232), and a relative link in a tracked Markdown file resolves.
tests/test_template.py runs the script on a fresh render; it keeps checking
after the project edits its own files.

Run: python3 -m unittest discover -s tests -v
"""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / ".github" / "scripts" / "check-docs.sh"
SH = shutil.which("sh")
GIT = ("git", "-c", "core.autocrlf=false", "-c", "core.safecrlf=false")
TIMEOUT_SECONDS = 30
LIMIT = 200
SUMMARY = "docs/PROJECT_SESSION_SUMMARY.md"
WORD_LIMIT = 2000
SCOPED = "---\npaths:\n  - \"src/**\"\n---\n"


def _lines(count: int, head: str = "") -> str:
    """head followed by enough lines to make count lines in all."""
    return head + "".join(f"line {number}\n" for number in range(count - head.count("\n")))


def setUpModule() -> None:
    """Fail, never skip, when sh or git is missing (the `test` contract)."""
    for tool in ("sh", "git"):
        if shutil.which(tool) is None:
            raise RuntimeError(f"{tool} not found on PATH; on Windows, put Git Bash on the PATH")


class CheckDocsTest(unittest.TestCase):
    def _check(self, files: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
        """Stage files in a new repository and run the script there with args."""
        with tempfile.TemporaryDirectory() as tmp:
            repository = Path(tmp)
            subprocess.run([*GIT, "init", "-q"], cwd=repository, check=True, timeout=TIMEOUT_SECONDS)
            for name, content in files.items():
                path = repository / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content.encode("utf-8"))
            subprocess.run([*GIT, "add", "-A"], cwd=repository, check=True, timeout=TIMEOUT_SECONDS)
            return subprocess.run(
                [SH, str(SCRIPT), *args], cwd=repository, capture_output=True, text=True, timeout=TIMEOUT_SECONDS
            )

    def assertRejected(self, result: subprocess.CompletedProcess[str], *expected: str) -> None:
        self.assertEqual(result.returncode, 1, f"not rejected:\n{result.stdout}{result.stderr}")
        for text in expected:
            self.assertIn(text, result.stderr)

    def assertPassed(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, f"rejected valid files:\n{result.stderr}")
        self.assertEqual(result.stderr, "")

    def test_rules_under_the_limit_and_resolving_links_pass(self) -> None:
        self.assertPassed(self._check({
            "CLAUDE.md": _lines(LIMIT - 1, "# Rules\n\nSee [docs](docs/) and [core](.claude/rules/core.md#contracts).\n"),
            ".claude/rules/core.md": _lines(LIMIT - 1),
            "docs/guide.md": (
                "[Home](../README.md), [web](https://example.com/x.md), [mail](mailto:a@b.c), [here](#top)\n"
                "[ref]: ../CLAUDE.md\n"
            ),
            "README.md": "# Readme\n",
        }))

    def test_claude_md_at_the_limit_is_rejected(self) -> None:
        result = self._check({"CLAUDE.md": _lines(LIMIT)})
        self.assertRejected(result, "CLAUDE.md", f"{LIMIT} lines")

    def test_a_last_line_without_a_newline_counts(self) -> None:
        result = self._check({"CLAUDE.md": _lines(LIMIT - 1) + "last"})
        self.assertRejected(result, "CLAUDE.md", f"{LIMIT} lines")

    def test_an_always_loaded_rule_at_the_limit_is_rejected(self) -> None:
        result = self._check({".claude/rules/team.md": _lines(LIMIT)})
        self.assertRejected(result, ".claude/rules/team.md", f"{LIMIT} lines")

    def test_the_other_project_claude_md_and_nested_rules_count(self) -> None:
        # Memory docs: a project CLAUDE.md may live in .claude/, and rules
        # are discovered recursively
        result = self._check({".claude/CLAUDE.md": _lines(LIMIT), ".claude/rules/web/ui.md": _lines(LIMIT)})
        self.assertRejected(result, ".claude/CLAUDE.md", ".claude/rules/web/ui.md")

    def test_a_path_scoped_rule_has_no_limit(self) -> None:
        # It loads only when Claude reads a file its paths: match
        self.assertPassed(self._check({".claude/rules/src.md": _lines(LIMIT * 2, SCOPED)}))

    def test_a_long_document_that_is_not_a_rule_has_no_limit(self) -> None:
        self.assertPassed(self._check({"docs/long.md": _lines(LIMIT * 2)}))

    def test_a_session_summary_over_the_word_limit_is_rejected(self) -> None:
        result = self._check({SUMMARY: "word " * (WORD_LIMIT + 1)})
        self.assertRejected(result, SUMMARY, f"{WORD_LIMIT + 1} words")

    def test_a_session_summary_at_the_word_limit_passes(self) -> None:
        # Blank lines with CRLF endings hold no word
        self.assertPassed(self._check({SUMMARY: "two words\r\n\r\n" * (WORD_LIMIT // 2)}))

    def test_another_document_has_no_word_limit(self) -> None:
        self.assertPassed(self._check({"docs/long.md": "word " * (WORD_LIMIT + 1)}))

    def test_a_broken_inline_link_is_rejected(self) -> None:
        result = self._check({"docs/guide.md": "Read [the ADR](adr/0001-gone.md#context).\n"})
        self.assertRejected(result, "docs/guide.md", "adr/0001-gone.md#context")

    def test_a_broken_reference_link_is_rejected(self) -> None:
        result = self._check({"README.md": "Read [the guide][g].\n\n[g]: docs/missing.md\n"})
        self.assertRejected(result, "README.md", "docs/missing.md")

    def test_links_in_code_are_not_links(self) -> None:
        # CommonMark: code spans bind tighter than links, and a fenced block
        # is literal text, so neither renders a link to follow
        self.assertPassed(self._check({
            "docs/guide.md": "Write `[ADR N](NNNN-title.md)` to link.\n\n```md\n[x](missing.md)\n```\n\n~~~\n[y](gone.md)\n~~~\n",
        }))

    def test_a_footnote_definition_is_not_a_link(self) -> None:
        # GFM footnotes share the reference definition's shape, [^label]:
        self.assertPassed(self._check({"docs/guide.md": "Text.[^1]\n\n[^1]: See the vendor note.\n"}))

    def test_a_broken_link_in_a_footnote_is_rejected(self) -> None:
        result = self._check({"docs/guide.md": "Text.[^1]\n\n[^1]: See [the note](missing.md).\n"})
        self.assertRejected(result, "docs/guide.md", "missing.md")

    def test_every_problem_is_reported(self) -> None:
        result = self._check({
            "CLAUDE.md": _lines(LIMIT + 1),
            "a.md": "[a](missing-a.md)\n",
            "b.md": "[b](missing-b.md)\n",
        })
        self.assertRejected(result, "CLAUDE.md", "missing-a.md", "missing-b.md")

    def test_excluded_paths_are_not_checked(self) -> None:
        # This repository's template/ links resolve only after rendering
        result = self._check({"template/docs/x.md": "[x](missing.md)\n", "README.md": "[t](template/docs/x.md)\n"}, ":(exclude)template")
        self.assertPassed(result)

    def test_outside_a_git_repository_fails_with_the_cause(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run(
                [SH, str(SCRIPT)], cwd=tmp, capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
                env={"PATH": os.environ["PATH"], "GIT_CEILING_DIRECTORIES": str(Path(tmp).parent)},
            )
        self.assertEqual(result.returncode, 2)
        self.assertIn("git", result.stderr)


if __name__ == "__main__":
    unittest.main()
