"""Tests for the CI tools pinned in tools/ and bumped by Dependabot (#75).

Each tool directory gets a Dependabot entry (.github/dependabot.yml), so a pin
does not drift behind its security fixes. Dependabot bumps the Claude Code CLI
in package.json and the lockfile but not npm's ``allowScripts``, which names
the one version whose ``postinstall`` was reviewed (npm docs, "npm
install-scripts": approve "writes pinned entries (``pkg@1.2.3``)"). A bump
would leave that approval on the old version: npm 11 only warns and runs the
script anyway, npm 12 skips it silently ("Install commands silently skip
lifecycle scripts for any dependency that does not have a matching entry").
This test makes the Dependabot pull request fail until someone reviews the new
version and approves it.

Run: python3 -m unittest discover -s tests -v
"""

import json
import os
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
CLAUDE_CLI = TOOLS / "claude-cli"
CLAUDE_PACKAGE = "@anthropic-ai/claude-code"
DEPENDABOT = ROOT / ".github" / "dependabot.yml"


class ClaudeCliTest(unittest.TestCase):
    def test_allow_scripts_approves_the_locked_version(self):
        manifest = json.loads((CLAUDE_CLI / "package.json").read_text(encoding="utf-8"))
        lockfile = json.loads((CLAUDE_CLI / "package-lock.json").read_text(encoding="utf-8"))
        locked = lockfile["packages"][f"node_modules/{CLAUDE_PACKAGE}"]["version"]
        approved = [key for key in manifest.get("allowScripts", {}) if key.startswith(f"{CLAUDE_PACKAGE}@")]
        self.assertEqual(
            approved,
            [f"{CLAUDE_PACKAGE}@{locked}"],
            f"allowScripts does not approve the locked {CLAUDE_PACKAGE}@{locked}: review the new version's "
            f"postinstall, then run `npm install-scripts approve {CLAUDE_PACKAGE}` in tools/claude-cli "
            "and delete the old entry",
        )


class DependabotTest(unittest.TestCase):
    def test_every_pinned_tool_has_a_dependabot_entry(self):
        config = DEPENDABOT.read_text(encoding="utf-8")
        covered = set(re.findall(r'^\s*directory:\s*"(/[^"]*)"', config, re.MULTILINE))
        for tool in sorted(path for path in TOOLS.iterdir() if path.is_dir()):
            with self.subTest(tool=tool.name):
                self.assertIn(
                    f"/tools/{tool.name}",
                    covered,
                    f".github/dependabot.yml has no entry for tools/{tool.name}: add one with the "
                    "7-day cooldown, or record in an ADR why the tool stays manual",
                )

    def test_no_entry_outside_github_actions_points_under_dot_github(self):
        # GitHub refuses Dependabot pull requests that change another
        # ecosystem's files under .github/ ("The request contains invalid or
        # unauthorized changes", #82)
        config = DEPENDABOT.read_text(encoding="utf-8")
        entries = re.findall(
            r'package-ecosystem:\s*"([^"]+)"[ \t]*\n[ \t]*director(?:y|ies):[ \t]*(\S.*)$', config, re.MULTILINE
        )
        entries = [(ecosystem, value) for ecosystem, value in entries if re.fullmatch(r'"[^"]*"|\[\s*"[^"]*"(\s*,\s*"[^"]*")*\s*\]', value.strip())]
        declared = len(re.findall(r"^\s*- package-ecosystem:", config, re.MULTILINE))
        self.assertEqual(
            len(entries),
            declared,
            "an entry of .github/dependabot.yml was not parsed: write `directory:` or a one-line `directories:` "
            "list, quoted, on the line after `package-ecosystem:`, so this test can check it",
        )
        for ecosystem, directories in entries:
            if ecosystem == "github-actions":
                continue
            for directory in re.findall(r'"([^"]*)"', directories):
                with self.subTest(ecosystem=ecosystem, directory=directory):
                    self.assertFalse(
                        directory.startswith("/.github"),
                        f"the {ecosystem} entry points at {directory}: GitHub refuses Dependabot's pull request "
                        "for files under .github/ outside github-actions (#82); keep the manifest outside .github/",
                    )


def _workflow_directories():
    # Every .github/workflows holding YAML, as Dependabot names it: "/" reads
    # the root one, any other directory is read as is, its *.yml and *.yaml
    # only, so a template's .jinja workflow is never bumped (dependabot-core,
    # github_actions file_fetcher.rb workflow_files and constants.rb
    # MANIFEST_FILE_PATTERN, commit 51cb2e3)
    found = []
    for current, subdirs, files in os.walk(ROOT):
        subdirs[:] = [name for name in subdirs if name not in {".git", ".venv", "node_modules"}]
        path = Path(current)
        if path.name == "workflows" and path.parent.name == ".github" and any(re.search(r"\.ya?ml$", f) for f in files):
            relative = path.parent.parent.relative_to(ROOT).as_posix()
            found.append("/" if relative == "." else f"/{relative}/.github/workflows")
    return sorted(found)


class GithubActionsEntryTest(unittest.TestCase):
    # The template keeps copies of the root workflows (core-checks.yml), and
    # tests/test_template.py fails when a copy differs from the root one
    # (#149): Dependabot has to bump both copies in the same pull request
    def setUp(self):
        config = DEPENDABOT.read_text(encoding="utf-8")
        match = re.search(r'- package-ecosystem:\s*"github-actions"\n(.*?)(?=\n\s*- package-ecosystem:|\Z)', config, re.DOTALL)
        self.assertIsNotNone(match, ".github/dependabot.yml has no github-actions entry")
        self.entry = match.group(1)

    def test_covers_every_workflow_directory(self):
        listed = re.search(r"^\s*director(?:y|ies):\s*(.+)$", self.entry, re.MULTILINE)
        covered = set(re.findall(r'"(/[^"]*)"', listed.group(1))) if listed else set()
        self.assertEqual(
            [directory for directory in _workflow_directories() if directory not in covered],
            [],
            "the github-actions entry of .github/dependabot.yml does not list these workflow directories: "
            "add each one to `directories:`",
        )

    def test_groups_each_update_across_directories(self):
        # Without group-by Dependabot opens one pull request per directory,
        # each bumping one copy only; dependency-name puts every directory's
        # bump of a dependency in one pull request (Dependabot options
        # reference, group-by)
        self.assertRegex(
            self.entry,
            r"(?m)^\s*group-by:\s*dependency-name\s*$",
            "the github-actions group of .github/dependabot.yml needs `group-by: dependency-name`, so one pull "
            "request bumps every copy of an action",
        )


if __name__ == "__main__":
    unittest.main()
