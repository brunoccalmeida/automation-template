"""Tests for the mission plugin hook that limits mission:researcher's Bash.

The researcher gets Bash only to run scripts/fetch-source.sh, which downloads
one source and prints its text (#183). A plugin subagent cannot carry hooks of
its own ("plugin subagents don't support the hooks, mcpServers, or
permissionMode frontmatter fields", Subagents), so the plugin's hooks.json
holds a PreToolUse hook on Bash. It fires for every Bash call of the session,
and the input carries ``agent_type`` when the call comes from a subagent: for a
plugin subagent, the plugin-scoped name, here ``mission:researcher`` (Hooks
reference, "Common input fields" and "SubagentStart").

The decision is made in code, not by the model (OWASP LLM06:2025, "Complete
mediation"): a researcher call passes only in the exact form the agent file
gives; every other researcher call is denied; calls from anyone else are left
alone, silently.

Each test runs the command exactly as hooks/hooks.json declares it, through
``sh -c`` with ``CLAUDE_PLUGIN_ROOT`` exported, the way Claude Code runs a
shell-form plugin hook (Hooks reference, "Exec form and shell form").

Run: python3 -m unittest discover -s tests -v
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

PLUGIN_ROOT = Path(__file__).resolve().parent.parent / "plugins" / "mission"
HOOKS_FILE = PLUGIN_ROOT / "hooks" / "hooks.json"
SH = shutil.which("sh")
TIMEOUT_SECONDS = 30
RESEARCHER = "mission:researcher"


def setUpModule() -> None:
    """Fail, never skip, when ``sh`` is missing (see the ``test`` contract)."""
    if SH is None:
        raise RuntimeError("sh not found on PATH; the hook tests run the hooks through it")


def guard_handler() -> dict:
    """The single PreToolUse handler on Bash that guards the researcher."""
    config = json.loads(HOOKS_FILE.read_text(encoding="utf-8"))
    groups = [group for group in config["hooks"].get("PreToolUse", []) if group.get("matcher") == "Bash"]
    if len(groups) != 1:
        raise AssertionError(f"expected one PreToolUse group on Bash in {HOOKS_FILE}, found {len(groups)}")
    (handler,) = groups[0]["hooks"]
    return handler


def fetch_command(root: str, url: str) -> str:
    """The one command the agent file tells the researcher to run."""
    return f"sh \"{root}/scripts/fetch-source.sh\" '{url}'"


def run_guard(command: str, agent_type: str | None, plugin_root: str, description: str = "Fetch a source") -> subprocess.CompletedProcess:
    hook_input = {
        "session_id": "s1",
        "transcript_path": "/tmp/t.jsonl",
        "cwd": "/home/user/project",
        "permission_mode": "default",
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command, "description": description, "timeout": 120000},
        "tool_use_id": "toolu_01",
    }
    if agent_type is not None:
        hook_input["agent_id"] = "agent-1"
        hook_input["agent_type"] = agent_type
    return subprocess.run(
        [SH, "-c", guard_handler()["command"]],
        input=json.dumps(hook_input),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "CLAUDE_PLUGIN_ROOT": plugin_root},
        timeout=TIMEOUT_SECONDS,
        check=False,
    )


class ResearcherBashGuardTest(unittest.TestCase):
    root = PLUGIN_ROOT.as_posix()

    def assert_denied(self, run: subprocess.CompletedProcess) -> None:
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotEqual(run.stdout, "", "expected a deny decision, got no output (the call would run)")
        output = json.loads(run.stdout)["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "PreToolUse")
        self.assertEqual(output["permissionDecision"], "deny")
        self.assertIn("fetch-source.sh", output["permissionDecisionReason"])

    def assert_left_alone(self, run: subprocess.CompletedProcess) -> None:
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout, "")

    def test_lets_the_researcher_run_the_fetch_script(self) -> None:
        for url in (
            "https://code.claude.com/docs/en/tools-reference.md",
            "http://example.com/report.pdf",
            "https://example.com/a/b?x=1&y=(2)#sec-3.1",
            "https://example.com/path%27with%20encoded",
        ):
            with self.subTest(url=url):
                self.assert_left_alone(run_guard(fetch_command(self.root, url), RESEARCHER, self.root))

    def test_denies_every_other_researcher_command(self) -> None:
        url = "https://example.com/page"
        for command in (
            "ls",
            "curl https://example.com/page",
            f"bash \"{self.root}/scripts/fetch-source.sh\" '{url}'",
            f"sh \"{self.root}/scripts/other.sh\" '{url}'",
            f"sh \"/elsewhere/scripts/fetch-source.sh\" '{url}'",
            f"sh \"{self.root}/scripts/fetch-source.sh\" {url}",
            f"sh \"{self.root}/scripts/fetch-source.sh\" '{url}' '{url}'",
            fetch_command(self.root, url) + "; rm -rf ~",
            fetch_command(self.root, url) + " && curl https://evil.example",
            fetch_command(self.root, url) + "\nrm -rf ~",
            fetch_command(self.root, url) + " > out.txt",
            fetch_command(self.root, "https://example.com/it's"),
            fetch_command(self.root, "https://example.com/a b"),
            fetch_command(self.root, "file:///etc/passwd"),
            fetch_command(self.root, "ftp://example.com/f"),
            fetch_command(self.root, ""),
            "",
        ):
            with self.subTest(command=command):
                self.assert_denied(run_guard(command, RESEARCHER, self.root))

    def test_reads_the_command_not_a_quoted_copy_in_the_description(self) -> None:
        # The description holds the allowed form, verbatim or shaped as a
        # second key; the command itself is something else
        allowed = fetch_command(self.root, "https://x.example/")
        for description in (allowed, '", "command": "' + allowed):
            with self.subTest(description=description):
                self.assert_denied(run_guard("ls", RESEARCHER, self.root, description=description))

    def test_leaves_other_agents_and_the_main_session_alone(self) -> None:
        for agent_type in (None, "Explore", "mission:reviewer", "other:researcher", "mission:researcher2"):
            with self.subTest(agent_type=agent_type):
                self.assert_left_alone(run_guard("rm -rf build", agent_type, self.root))

    def test_accepts_a_plugin_root_given_with_backslashes(self) -> None:
        # Paths substituted into agent content use forward slashes on Windows,
        # but an exec-form or PowerShell hook keeps native backslashes (Plugin
        # components, "Path variables"): compare the two forms as one. The
        # native form of the real root, so the guard script is found; on
        # Windows it has backslashes, elsewhere it equals the POSIX form
        command = fetch_command(PLUGIN_ROOT.as_posix(), "https://example.com/")

        self.assert_left_alone(run_guard(command, RESEARCHER, str(PLUGIN_ROOT)))

    def test_denies_the_researcher_when_the_plugin_files_are_gone(self) -> None:
        # After an update, a running session can keep a plugin root that no
        # longer exists (#123); the fetch script is gone with it, and the
        # guard must not fail open for the researcher
        with tempfile.TemporaryDirectory() as tmp:
            removed = (Path(tmp) / "mission" / "e191f72559d3").as_posix()

            self.assert_denied(run_guard(fetch_command(removed, "https://example.com/"), RESEARCHER, removed))
            self.assert_left_alone(run_guard("ls", None, removed))
            self.assert_left_alone(run_guard("ls", "Explore", removed))


if __name__ == "__main__":
    unittest.main()
