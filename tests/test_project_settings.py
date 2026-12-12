"""Tests for the enforcement in the template-owned .claude/settings.json (#5).

This repository and every generated project share the file (ADR 0009, held
identical by tests/test_template.py), so the tests read this repository's copy.

Deny rules: Claude Code's matcher is not callable from a test, so the probes
run against the documented semantics (Permissions, "Wildcard patterns": a
``*`` matches any text, including spaces; a rule with no ``*`` matches one
exact command; "How path patterns match": a bare filename matches at any
depth, and a ``!`` deny pattern carves its paths out of the rules before it).
The commands were also seen blocking in the real Claude Code (the mission
record in #5's pull request lists them); these tests keep a later edit from
dropping or weakening a rule.

SessionStart hook: each test runs the command exactly as the settings declare
it, through ``sh -c`` with ``CLAUDE_PROJECT_DIR`` exported, the way Claude Code
runs a shell-form hook (Hooks reference, "Exec form and shell form"), with a
fake ``gh`` first on the PATH.

Run: python3 -m unittest discover -s tests -v
"""

import fnmatch
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parent.parent
SETTINGS = json.loads((ROOT / ".claude" / "settings.json").read_text(encoding="utf-8"))
SH = shutil.which("sh")
TIMEOUT_SECONDS = 30
SHELL_TOOLS = ("Bash", "PowerShell")
# Commands core.md forbids ("never --admin"; DIRTY is resolved by merge,
# never by force push) and ordinary commands that must still run
BLOCKED_COMMANDS = (
    "gh pr merge 12 --squash --admin",
    "gh pr merge --admin 12",
    "git push --force origin feat/x",
    "git push --force-with-lease origin feat/x",
    "git push -f origin feat/x",
    "git push origin feat/x -f",
    "git push origin +feat/x",
)
ALLOWED_COMMANDS = (
    "git push origin feat/x",
    "git push -u origin feat/x",
    "git push --follow-tags origin feat/x",
    "gh pr merge 12 --squash --auto",
)
BLOCKED_READS = (".env", ".env.local", "config/.env", "config/.env.production")
ALLOWED_READS = (".env.example", "config/.env.example", "README.md")
ISSUE_LINE = "71\tOPEN\tMission 3b: Enforce the rules in CI"
PR_LINE = "72\tfeat: enforce the rules in Claude Code\tfeat/5-claude-code-enforcement\tOPEN"


def _deny_rules(tool: str) -> list[str]:
    """The deny patterns for one tool, in order, without the Tool(...) wrapper."""
    prefix = f"{tool}("
    return [rule[len(prefix):-1] for rule in SETTINGS.get("permissions", {}).get("deny", []) if rule.startswith(prefix) and rule.endswith(")")]


def _command_denied(tool: str, command: str) -> bool:
    for pattern in _deny_rules(tool):
        regex = ".*".join(map(re.escape, pattern.split("*")))
        if re.fullmatch(regex, command, re.DOTALL):
            return True
        # A trailing " *" that is the only wildcard also matches the bare command
        if pattern.count("*") == 1 and pattern.endswith(" *") and command == pattern[:-2]:
            return True
    return False


def _read_denied(path: str) -> bool:
    """Bare filename patterns only: each matches the file name at any depth."""
    denied = False
    name = PurePosixPath(path).name
    for pattern in _deny_rules("Read"):
        negated = pattern.startswith("!")
        if fnmatch.fnmatchcase(name, pattern.lstrip("!")):
            denied = not negated
    return denied


def setUpModule() -> None:
    """Fail, never skip, when sh is missing: the hook runs through it."""
    if SH is None:
        raise RuntimeError("sh not found on PATH; the SessionStart hook test runs the hook through it")


class DenyRulesTest(unittest.TestCase):
    def test_forbidden_commands_are_denied_in_every_shell(self) -> None:
        for tool in SHELL_TOOLS:
            for command in BLOCKED_COMMANDS:
                with self.subTest(tool=tool, command=command):
                    self.assertTrue(_command_denied(tool, command), f"no {tool} deny rule matches: {command}")

    def test_ordinary_commands_are_not_denied(self) -> None:
        for tool in SHELL_TOOLS:
            for command in ALLOWED_COMMANDS:
                with self.subTest(tool=tool, command=command):
                    self.assertFalse(_command_denied(tool, command), f"a {tool} deny rule blocks an ordinary command: {command}")

    def test_env_files_are_denied_except_the_example(self) -> None:
        # A Read deny rule also blocks Edit and Write on the same path
        # (Permissions, "How path patterns match")
        for path in BLOCKED_READS:
            with self.subTest(path=path):
                self.assertTrue(_read_denied(path), f"no Read deny rule matches {path}")
        for path in ALLOWED_READS:
            with self.subTest(path=path):
                self.assertFalse(_read_denied(path), f"a Read deny rule blocks {path}")


class SessionStartHookTest(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.bin = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def _hook(self) -> dict:
        groups = SETTINGS.get("hooks", {}).get("SessionStart", [])
        self.assertEqual(len(groups), 1, f"expected one SessionStart group: {groups}")
        return groups[0]

    def _fake_gh(self, script: str) -> None:
        gh = self.bin / "gh"
        gh.write_text("#!/bin/sh\n" + script, encoding="utf-8", newline="\n")
        gh.chmod(0o755)

    def _run(self) -> subprocess.CompletedProcess:
        (handler,) = self._hook()["hooks"]
        env = {**os.environ, "CLAUDE_PROJECT_DIR": str(ROOT), "PATH": f"{self.bin}{os.pathsep}{os.environ['PATH']}"}
        return subprocess.run([SH, "-c", handler["command"]], cwd=ROOT, env=env, capture_output=True, text=True, timeout=TIMEOUT_SECONDS)

    def test_runs_on_a_new_session_and_after_clear_only(self) -> None:
        # resume and compact keep the conversation, which already has the state
        self.assertEqual(sorted(self._hook()["matcher"].split("|")), ["clear", "startup"])

    def test_lists_open_issues_and_pull_requests_and_points_at_the_summary(self) -> None:
        self._fake_gh(f'case "$1 $2" in\n"issue list") printf "{ISSUE_LINE}\\n" ;;\n"pr list") printf "{PR_LINE}\\n" ;;\nesac\n')
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("session-summary", result.stdout)
        self.assertIn(ISSUE_LINE, result.stdout)
        self.assertIn(PR_LINE, result.stdout)

    def test_says_none_for_an_empty_list(self) -> None:
        # gh prints nothing when no issue or pull request is open
        self._fake_gh("exit 0\n")
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(result.stdout, r"Open issues:\s*none")
        self.assertRegex(result.stdout, r"Open pull requests:\s*none")

    def test_names_the_cause_when_gh_fails(self) -> None:
        # Claude sees the reason instead of an empty list it would read as
        # "nothing open"
        self._fake_gh('echo "To get started with GitHub CLI, please run:  gh auth login" >&2\nexit 4\n')
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("gh issue list", result.stdout)
        self.assertIn("gh auth login", result.stdout)
        self.assertNotRegex(result.stdout, r"Open issues:\s*none")


# gh api's --jq output as the hook asks for it: the GHSA ID, a tab, then the
# line to show
TRACKED_ALERT = "GHSA-aaaa-bbbb-cccc\talert 3 high lodash (runtime) GHSA-aaaa-bbbb-cccc https://github.com/o/r/security/dependabot/3"
UNTRACKED_ALERT = "GHSA-67mh-4wv8-2f99\talert 15 moderate esbuild (development) GHSA-67mh-4wv8-2f99 https://github.com/o/r/security/dependabot/15"
ALERTS_TITLE = "Open Dependabot alerts no open issue cites"
HOOK_OUTPUT_CAP = 10_000


class SessionStartAlertsTest(SessionStartHookTest):
    """Dependabot alerts no open issue tracks (#141): GitHub notifies only for
    critical and high alerts, so a moderate one can stay open unseen."""

    def _fake_api(self, alerts: str, issues: str) -> None:
        """A gh whose `api` call prints alerts or issues as --jq would."""
        self._fake_gh(
            'case "$*" in\n'
            f"*dependabot/alerts?state=open*) {alerts} ;;\n"
            f"*/issues*) {issues} ;;\n"
            "esac\n"
        )

    def _alerts_section(self, stdout: str) -> str:
        self.assertIn(ALERTS_TITLE, stdout)
        return stdout[stdout.index(ALERTS_TITLE):]

    def test_lists_an_alert_no_open_issue_cites(self) -> None:
        self._fake_api(
            f"printf '%s\\n' '{TRACKED_ALERT}' '{UNTRACKED_ALERT}'",
            "printf '%s\\n' 'Bump lodash' 'Fixes GHSA-aaaa-bbbb-cccc.'",
        )
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        section = self._alerts_section(result.stdout)
        self.assertIn(UNTRACKED_ALERT.split("\t")[1], section)
        self.assertNotIn("lodash", section)

    def test_says_none_when_every_alert_is_tracked(self) -> None:
        self._fake_api(f"printf '%s\\n' '{TRACKED_ALERT}'", "printf '%s\\n' 'Fixes GHSA-aaaa-bbbb-cccc.'")
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(self._alerts_section(result.stdout), r"^[^\n]*:\s*none")

    def test_says_none_with_no_open_alert(self) -> None:
        self._fake_api("exit 0", "exit 0")
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertRegex(self._alerts_section(result.stdout), r"^[^\n]*:\s*none")

    def test_names_the_cause_when_the_alerts_are_unreadable(self) -> None:
        # Alerts turned off, or a token without security_events or
        # public_repo, must not read as "none"
        self._fake_api('echo "gh: Dependabot alerts are disabled for this repository. (HTTP 403)" >&2; exit 1', "exit 0")
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        section = self._alerts_section(result.stdout)
        self.assertIn("unavailable", section)
        self.assertIn("HTTP 403", section)
        self.assertNotRegex(section, r"^[^\n]*:\s*none")

    def test_names_the_cause_when_the_issues_are_unreadable(self) -> None:
        # Without the issues no alert can be called tracked
        self._fake_api(f"printf '%s\\n' '{TRACKED_ALERT}'", 'echo "gh: Bad credentials (HTTP 401)" >&2; exit 1')
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        section = self._alerts_section(result.stdout)
        self.assertIn("unavailable", section)
        self.assertIn("HTTP 401", section)
        self.assertNotRegex(section, r"^[^\n]*:\s*none")

    def test_stays_within_the_hook_output_cap_with_many_alerts(self) -> None:
        # SessionStart output past 10,000 characters is cut (Hooks reference)
        alert = UNTRACKED_ALERT.replace("15", "$i")
        self._fake_api(f"i=0; while [ $i -lt 500 ]; do i=$((i+1)); printf '%s\\n' \"{alert}\"; done", "exit 0")
        result = self._run()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertLess(len(result.stdout), HOOK_OUTPUT_CAP)
        section = self._alerts_section(result.stdout)
        self.assertIn("alert 1 moderate", section)
        self.assertIn("500", section)


if __name__ == "__main__":
    unittest.main()
