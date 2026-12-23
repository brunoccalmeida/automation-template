"""Mechanical guards for this repository's own Markdown (#62).

Each test guards an author error the reviewer caught in a merged mission:
a relative link left pointing at a moved path (#83) and a table row split
by a stray line break (#73), a path-scoped rule whose patterns no longer
match a file, so it never loads (#100), an ADR missing from the index
(#223), or a session summary that grew into a history (#229). template/ is left out: its links
resolve only after rendering, and test_template.py checks them in the
generated project. So is the eval plugin's copy of a template skill
(evals/flaky-triage/skills/): test_template.py keeps it identical to the
template's file, whose links it checks in the generated project.
"""

import re
import subprocess
import unittest
from pathlib import Path

from test_template import _relative_links

ROOT = Path(__file__).resolve().parent.parent

# An unescaped pipe separates cells, inside code spans too (GFM spec 0.29,
# section 4.10, example 200).
PIPE = re.compile(r"(?<!\\)\|")
DELIMITER_ROW = re.compile(r"\s*\|?\s*:?-+:?\s*(\|\s*:?-+:?\s*)*\|?\s*")
FENCE = re.compile(r"\s*(```|~~~)")
RULES = ROOT / ".claude" / "rules"
FRONTMATTER = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)
# Patterns a template-owned rule lists for files only some projects have
OPTIONAL_PATTERNS = {"AGENTS.md"}
# Byte-identical copies of template files (test_template.py enforces it)
TEMPLATE_COPIES = {"evals/flaky-triage/skills/flaky-triage/SKILL.md"}
# Every mission reads the summary at its start. Its text already said "only
# the state and the next mission" while it grew from 1,107 to 7,137 words
# (#229), so the size is checked. The number is a judgment, the target of #229
SESSION_SUMMARY = ROOT / "docs" / "PROJECT_SESSION_SUMMARY.md"
SESSION_SUMMARY_WORD_LIMIT = 2000
CI_WORKFLOW = ROOT / ".github" / "workflows" / "ci.yml"
DOCS_PATHSPECS = re.compile(r"^\s*docs-pathspecs:\s*'([^']*)'\s*$", re.MULTILINE)


def _tracked(*patterns: str) -> list[str]:
    return subprocess.run(
        ["git", "ls-files", *patterns], cwd=ROOT, capture_output=True, text=True, check=True
    ).stdout.split()


def _documents() -> list[Path]:
    return [ROOT / name for name in _tracked("*.md") if not name.startswith("template/") and name not in TEMPLATE_COPIES]


def _rule_paths(rule: Path) -> list[str]:
    """The patterns of a rule's `paths:`: a YAML list, quoted or not, or a comma-separated string."""
    frontmatter = FRONTMATTER.match(rule.read_text(encoding="utf-8"))
    if not frontmatter:
        return []
    inline = re.search(r"(?m)^paths:[ \t]*(\S.*)$", frontmatter.group(1))
    items = inline.group(1).strip("\"'").split(",") if inline else re.findall(r"(?m)^\s+-\s+(.+)$", frontmatter.group(1))
    return [item.strip().strip("\"'") for item in items]


def _glob_regex(pattern: str) -> re.Pattern[str]:
    """A `paths:` pattern as a regex over repository-relative paths.

    Follows the forms the memory docs list (Path-specific rules): `**` spans
    folders, `*` stays inside one, a leading `/` anchors to the root, and a
    pattern with no `/` matches at any depth. Brace expansion is not handled.
    """
    anchored = pattern.startswith("/")
    pattern = pattern.lstrip("/")
    parts = re.split(r"(\*\*/|\*\*|\*|\?)", pattern)
    tokens = {"**/": "(?:.*/)?", "**": ".*", "*": "[^/]*", "?": "[^/]"}
    body = "".join(tokens.get(part, re.escape(part)) for part in parts)
    if "/" not in pattern and not anchored:
        body = "(?:.*/)?" + body
    return re.compile(body)


def _broken_links(document: Path) -> list[str]:
    return [
        target
        for target in _relative_links(document.read_text(encoding="utf-8"))
        if not (document.parent / target.split("#")[0]).exists()
    ]


def _malformed_table_rows(markdown: str) -> list[str]:
    """Body rows that do not start with a pipe or whose cell count differs from the header's.

    GFM renders both without a warning: a line with no pipe after a table
    becomes a row of empty cells, and extra cells are dropped (examples 202
    and 204). Requiring a leading pipe and the header's count is this
    repository's convention, stricter than the spec.
    """
    lines = markdown.splitlines()
    found = []
    in_fence = False
    index = 0
    while index < len(lines) - 1:
        line = lines[index]
        if FENCE.match(line):
            in_fence = not in_fence
        elif not in_fence and line.lstrip().startswith("|") and DELIMITER_ROW.fullmatch(lines[index + 1]):
            cells = len(PIPE.findall(line))
            index += 2
            while index < len(lines) and lines[index].strip():
                row = lines[index]
                if not row.lstrip().startswith("|") or len(PIPE.findall(row)) != cells:
                    found.append(f"{index + 1}: {row[:60]}")
                index += 1
            continue
        index += 1
    return found


class RepositoryDocsTest(unittest.TestCase):
    def test_relative_links_resolve(self) -> None:
        broken = [
            f"{document.relative_to(ROOT).as_posix()} -> {target}"
            for document in _documents()
            for target in _broken_links(document)
        ]
        self.assertEqual(broken, [], "links to files that do not exist")

    def test_table_rows_match_their_header(self) -> None:
        malformed = [
            f"{document.relative_to(ROOT).as_posix()}:{row}"
            for document in _documents()
            for row in _malformed_table_rows(document.read_text(encoding="utf-8"))
        ]
        self.assertEqual(malformed, [], "table rows that render wrong (split row or wrong cell count)")

    def test_every_adr_is_in_the_index(self) -> None:
        index = ROOT / "docs" / "adr" / "README.md"
        rows = re.findall(r"(?m)^\| \[\d{4}\]\(([^)]+)\) \|", index.read_text(encoding="utf-8"))
        records = [Path(name).name for name in _tracked("docs/adr/[0-9]*.md")]
        self.assertEqual(rows, sorted(records), "docs/adr/README.md must have one row per ADR, in order")

    def test_session_summary_stays_short(self) -> None:
        words = len(SESSION_SUMMARY.read_text(encoding="utf-8").split())
        self.assertLessEqual(
            words,
            SESSION_SUMMARY_WORD_LIMIT,
            f"{SESSION_SUMMARY.name} has {words} words: keep the state and the next mission, and move the rest "
            "to where its first paragraph says",
        )

    def test_path_scoped_rules_match_a_file(self) -> None:
        # A rule loads only when Claude reads, writes or edits a file its
        # `paths:` matches (memory docs, Path-specific rules); a pattern that
        # matches nothing turns the rule off without a warning
        files = _tracked()
        unmatched = [
            f"{rule.name}: {pattern}"
            for rule in sorted(RULES.glob("*.md"))
            for pattern in _rule_paths(rule)
            if pattern not in OPTIONAL_PATTERNS and not any(_glob_regex(pattern).fullmatch(name) for name in files)
        ]
        self.assertEqual(unmatched, [], "path-scoped rule patterns that match no tracked file")

    def test_ci_docs_check_skips_the_same_files(self) -> None:
        # The CI docs check gets its excludes from docs-pathspecs in ci.yml,
        # this file from template/ and TEMPLATE_COPIES: a path added to one
        # list only fails in CI or goes unchecked there (#175). Git expands
        # the pathspecs as check-docs.sh does, split on spaces like the job.
        found = DOCS_PATHSPECS.findall(CI_WORKFLOW.read_text(encoding="utf-8"))
        self.assertEqual(len(found), 1, f"expected one docs-pathspecs line in {CI_WORKFLOW.name}, found {found}")
        in_ci = set(_tracked("--", "*.md", *found[0].split()))
        here = {document.relative_to(ROOT).as_posix() for document in _documents()}
        self.assertEqual(
            {"checked only in CI": sorted(in_ci - here), "checked only by this test": sorted(here - in_ci)},
            {"checked only in CI": [], "checked only by this test": []},
            "docs-pathspecs in ci.yml and template/ plus TEMPLATE_COPIES here must exclude the same files",
        )


if __name__ == "__main__":
    unittest.main()
