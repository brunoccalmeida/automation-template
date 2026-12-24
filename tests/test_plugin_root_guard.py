"""Tests for the mission plugin hook that stops a skill whose plugin files are gone.

A running session keeps the plugin root it loaded at startup or at its last
/reload-plugins (Plugin loading reference, "When auto-update runs"). In
#123 that directory had already been removed when /mission:ship-pr ran, so
every script the skill calls failed with exit 127, the fresh-chat guard
included. This guard is written inline in hooks/hooks.json, so it runs with
no file under the plugin root, and blocks the command with a message to run
/reload-plugins.

Each test runs the command exactly as hooks/hooks.json declares it, through
``sh -c`` with ``CLAUDE_PLUGIN_ROOT`` exported, the way Claude Code runs a
shell-form plugin hook (Hooks reference, "Exec form and shell form").

Run: python3 -m unittest discover -s tests -v
"""

import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent / "plugins" / "mission"
HOOKS_FILE = PLUGIN_ROOT / "hooks" / "hooks.json"
SH = shutil.which("sh")
TIMEOUT_SECONDS = 30
GUARDED = ("mission:ship-pr", "mission:ship-dependabot", "mission:close-mission")


def setUpModule() -> None:
    """Fail, never skip, when ``sh`` is missing (see the ``test`` contract)."""
    if SH is None:
        raise RuntimeError("sh not found on PATH; the hook tests run the hooks through it")


def guard_group() -> dict:
    """The UserPromptExpansion group whose command checks the plugin root."""
    config = json.loads(HOOKS_FILE.read_text(encoding="utf-8"))
    groups = [
        group
        for group in config["hooks"]["UserPromptExpansion"]
        if any("[ -d" in handler["command"] for handler in group["hooks"])
    ]
    if len(groups) != 1:
        raise AssertionError(f"expected one plugin-root guard in {HOOKS_FILE}, found {len(groups)}")
    return groups[0]


def run_guard(command_name: str, plugin_root: str) -> subprocess.CompletedProcess:
    (handler,) = guard_group()["hooks"]
    hook_input = {
        "session_id": "s1",
        "hook_event_name": "UserPromptExpansion",
        "expansion_type": "slash_command",
        "command_name": command_name,
        "command_source": "plugin",
        "prompt": f"/{command_name} 42",
    }
    return subprocess.run(
        [SH, "-c", handler["command"]],
        input=json.dumps(hook_input),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "CLAUDE_PLUGIN_ROOT": plugin_root},
        timeout=TIMEOUT_SECONDS,
        check=False,
    )


class PluginRootGuardTest(unittest.TestCase):
    def test_blocks_when_the_plugin_root_was_removed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            # A version directory that an update removed, as in #123
            removed = (Path(tmp) / "mission" / "e191f72559d3").as_posix()
            for command in GUARDED:
                with self.subTest(command=command):
                    run = run_guard(command, removed)

                    self.assertEqual(run.returncode, 0, run.stderr)
                    decision = json.loads(run.stdout)
                    self.assertEqual(decision["decision"], "block")
                    self.assertIn("/reload-plugins", decision["reason"])

    def test_allows_silently_when_the_plugin_root_exists(self) -> None:
        for command in GUARDED:
            with self.subTest(command=command):
                run = run_guard(command, PLUGIN_ROOT.as_posix())

                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(run.stdout, "")


class GuardMatcherTest(unittest.TestCase):
    """The matcher contains ':', so Claude Code reads it as an unanchored
    JavaScript regular expression (Hooks reference, "Matcher patterns");
    Python's re.search agrees with RegExp.prototype.test for this pattern."""

    def test_matches_the_skills_that_run_plugin_scripts(self) -> None:
        for command in GUARDED:
            with self.subTest(command=command):
                self.assertRegex(command, guard_group()["matcher"])

    def test_does_not_match_other_commands(self) -> None:
        for command in ("mission:ship-pr-later", "other:mission:ship-pr", "ship-pr", "mission:close-mission2", "mission:ship-dependabot2"):
            with self.subTest(command=command):
                self.assertIsNone(re.search(guard_group()["matcher"], command))


if __name__ == "__main__":
    unittest.main()
