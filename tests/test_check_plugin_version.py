"""Tests for the mission plugin hook that warns when the installed plugin is outdated.

Each test runs the command exactly as plugins/mission/hooks/hooks.json
declares it, through ``sh -c`` with ``CLAUDE_PLUGIN_ROOT`` exported, the way
Claude Code runs a shell-form plugin hook (Hooks reference, "Exec form and
shell form").

The plugin root is a synthetic cache entry shaped like a real one: a
directory named after the installed version, the commit SHA shortened to 12
characters (Plugin loading reference, "How Claude Code computes the
version"), holding the hook script and a manifest whose ``repository`` is a
local git repository. ``git ls-remote`` reads it without network, so the
published version is under the test's control.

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
GIT = shutil.which("git")
TIMEOUT_SECONDS = 30
UPDATE_COMMAND = "claude plugin update mission@brunoccalmeida-plugins"
# The SessionStart sources the hook runs on: a new session, and /clear, the
# usual start of a mission in a long-lived session (issue #194)
SOURCES = ("startup", "clear")


def setUpModule() -> None:
    """Fail, never skip, when a tool the hooks need is missing.

    The ``test`` contract lists these tools as preconditions; skipping would
    print OK without testing the hooks, an error passing in silence.
    """
    missing = [name for name, path in (("sh", SH), ("git", GIT)) if path is None]
    if missing:
        raise RuntimeError(f"not found on PATH: {', '.join(missing)}; the hook tests run the hooks through them")


def session_start_hooks() -> list[dict]:
    """The SessionStart matcher groups the plugin declares."""
    config = json.loads(HOOKS_FILE.read_text(encoding="utf-8"))
    return config["hooks"]["SessionStart"]


def git(*args: str, cwd: Path) -> str:
    identity = {
        "GIT_AUTHOR_NAME": "test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }
    run = subprocess.run(
        [GIT, *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        env={**os.environ, **identity},
        timeout=TIMEOUT_SECONDS,
        check=True,
    )
    return run.stdout.strip()


def make_published_repository(directory: Path) -> tuple[Path, str]:
    """A git repository with one commit; returns its path and HEAD SHA."""
    repository = directory / "published repo"
    repository.mkdir()
    git("init", "--quiet", cwd=repository)
    git("commit", "--quiet", "--allow-empty", "-m", "publish", cwd=repository)
    return repository, git("rev-parse", "HEAD", cwd=repository)


def commit_file(repository: Path, name: str, content: str) -> str:
    """Commit one file to the published repository; returns the new HEAD SHA."""
    path = repository / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")
    git("add", "--", name, cwd=repository)
    git("commit", "--quiet", "-m", f"change {name}", cwd=repository)
    return git("rev-parse", "HEAD", cwd=repository)


def make_cache_entry(directory: Path, version: str, repository: str | None) -> Path:
    """A plugin root like cache/<marketplace>/mission/<version>/."""
    root = directory / "cache" / version
    (root / "scripts").mkdir(parents=True)
    (root / ".claude-plugin").mkdir()
    for script in (PLUGIN_ROOT / "scripts").iterdir():
        shutil.copy(script, root / "scripts" / script.name)
    manifest = {"name": "mission", "description": "test"}
    if repository is not None:
        manifest["repository"] = repository
    (root / ".claude-plugin" / "plugin.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return root


def run_hook(
    plugin_root: Path, source: str = "startup", env: dict[str, str] | None = None
) -> subprocess.CompletedProcess:
    """Run the declared SessionStart command against this plugin root."""
    (group,) = session_start_hooks()
    (handler,) = [hook for hook in group["hooks"] if "check-plugin-version.sh" in hook["command"]]
    hook_input = {
        "session_id": "s1",
        "transcript_path": str(plugin_root / "transcript.jsonl"),
        "cwd": str(plugin_root),
        "hook_event_name": "SessionStart",
        "source": source,
    }
    return subprocess.run(
        [SH, "-c", handler["command"]],
        input=json.dumps(hook_input),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "CLAUDE_PLUGIN_ROOT": plugin_root.as_posix(), **(env or {})},
        timeout=TIMEOUT_SECONDS,
        check=False,
    )


class CheckPluginVersionTest(unittest.TestCase):
    def setUp(self) -> None:
        # A space in the path proves the command keeps it one argument
        self.directory = Path(tempfile.mkdtemp(prefix="plugin version "))
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        self.repository, self.published = make_published_repository(self.directory)

    def assert_silent(self, run: subprocess.CompletedProcess) -> None:
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.strip(), "", "nothing may reach the user or Claude's context")

    def assert_fails_open(self, run: subprocess.CompletedProcess, reason: str) -> None:
        self.assert_silent(run)
        # The specific reason, so an earlier exit cannot pass for this one
        self.assertIn(reason, run.stderr, "failing open must say why on stderr")
        self.assertIn("skipping", run.stderr)

    def test_warns_when_the_installed_version_is_not_the_published_one(self) -> None:
        installed = "0123456789ab"
        root = make_cache_entry(self.directory, installed, self.repository.as_posix())

        for source in SOURCES:
            with self.subTest(source=source):
                run = run_hook(root, source)

                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertNotEqual(run.stdout.strip(), "", f"no warning printed; stderr: {run.stderr}")
                output = json.loads(run.stdout)
                # systemMessage is the "warning message shown to the user"
                # (Hooks reference, JSON output)
                message = output["systemMessage"]
                self.assertIn(installed, message)
                self.assertIn(self.published[:12], message)
                self.assertIn(UPDATE_COMMAND, message)

    def test_tells_claude_when_the_installed_version_is_not_the_published_one(self) -> None:
        # additionalContext reaches Claude's context "before the first prompt"
        # (Hooks reference, SessionStart decision control), so the mission
        # proposal can say to update first; systemMessage alone scrolls away
        # and Claude never sees it (issue #194)
        installed = "0123456789ab"
        root = make_cache_entry(self.directory, installed, self.repository.as_posix())

        for source in SOURCES:
            with self.subTest(source=source):
                run = run_hook(root, source)

                self.assertNotEqual(run.stdout.strip(), "", f"no warning printed; stderr: {run.stderr}")
                output = json.loads(run.stdout)
                self.assertEqual(set(output), {"systemMessage", "hookSpecificOutput"})
                specific = output["hookSpecificOutput"]
                self.assertEqual(set(specific), {"hookEventName", "additionalContext"})
                self.assertEqual(specific["hookEventName"], "SessionStart")
                context = specific["additionalContext"]
                self.assertIn(installed, context)
                self.assertIn(self.published[:12], context)
                self.assertIn(UPDATE_COMMAND, context)
                self.assertIn("/reload-plugins", context)
                self.assertIn("before starting a mission", context)

    def test_warning_says_what_the_update_restart_means(self) -> None:
        # The update ends with the CLI's "Restart to apply changes", the last
        # message the reader sees, and it does not say what to restart: the
        # open session keeps its loaded version until /reload-plugins or a
        # new session (CLI reference, "plugin update"; issue #25)
        root = make_cache_entry(self.directory, "0123456789ab", self.repository.as_posix())

        run = run_hook(root)

        self.assertNotEqual(run.stdout.strip(), "", f"no warning printed; stderr: {run.stderr}")
        message = json.loads(run.stdout)["systemMessage"]
        self.assertIn("Restart to apply changes", message)
        self.assertIn("/reload-plugins", message)
        self.assertIn("new session", message)

    def test_is_silent_when_the_installed_version_is_the_published_one(self) -> None:
        # Silent means nothing enters Claude's context either: plain stdout
        # from SessionStart is added to it (Hooks reference, Exit code 0)
        root = make_cache_entry(self.directory, self.published[:12], self.repository.as_posix())

        for source in SOURCES:
            with self.subTest(source=source):
                self.assert_silent(run_hook(root, source))

    def run_with_temporary_directory(self, root: Path) -> subprocess.CompletedProcess:
        """Run the hook with a TMPDIR of its own and check that it is left empty."""
        temporary = self.directory / "hook tmp"
        temporary.mkdir(exist_ok=True)
        run = run_hook(root, env={"TMPDIR": temporary.as_posix()})
        self.assertEqual(list(temporary.iterdir()), [], "the hook left a temporary directory behind")
        return run

    def assert_warns(self, run: subprocess.CompletedProcess, installed: str, published: str) -> None:
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotEqual(run.stdout.strip(), "", f"no warning printed; stderr: {run.stderr}")
        message = json.loads(run.stdout)["systemMessage"]
        self.assertIn(installed[:12], message)
        self.assertIn(published[:12], message)

    def test_is_silent_when_the_merges_since_did_not_touch_the_plugin(self) -> None:
        # HEAD moves with every merge, but the update would install the same files
        installed = commit_file(self.repository, "plugins/mission/README.md", "one\n")
        commit_file(self.repository, "docs/summary.md", "state\n")
        root = make_cache_entry(self.directory, installed[:12], self.repository.as_posix())

        self.assert_silent(self.run_with_temporary_directory(root))

    def test_is_silent_when_a_plugin_change_was_reverted(self) -> None:
        installed = commit_file(self.repository, "plugins/mission/README.md", "one\n")
        commit_file(self.repository, "plugins/mission/README.md", "two\n")
        commit_file(self.repository, "plugins/mission/README.md", "one\n")
        root = make_cache_entry(self.directory, installed[:12], self.repository.as_posix())

        self.assert_silent(self.run_with_temporary_directory(root))

    def test_warns_when_the_plugin_changed_before_the_last_merge(self) -> None:
        # The last merge alone does not touch the plugin; an earlier one does
        installed = commit_file(self.repository, "plugins/mission/README.md", "one\n")
        commit_file(self.repository, "plugins/mission/README.md", "two\n")
        published = commit_file(self.repository, "docs/summary.md", "state\n")
        root = make_cache_entry(self.directory, installed[:12], self.repository.as_posix())

        run = self.run_with_temporary_directory(root)

        self.assert_warns(run, installed, published)
        self.assertEqual(run.stderr, "", "a comparison that worked has nothing to report")

    def test_warns_when_the_installed_commit_is_not_in_the_published_history(self) -> None:
        published = commit_file(self.repository, "plugins/mission/README.md", "one\n")
        root = make_cache_entry(self.directory, "0123456789ab", self.repository.as_posix())

        run = self.run_with_temporary_directory(root)

        self.assert_warns(run, "0123456789ab", published)
        self.assertIn("could not find plugins/mission in 0123456789ab", run.stderr)

    def test_warns_when_the_history_cannot_be_fetched(self) -> None:
        # ls-remote reads only the refs; without the objects, the fetch fails
        installed = commit_file(self.repository, "plugins/mission/README.md", "one\n")
        published = commit_file(self.repository, "docs/summary.md", "state\n")
        # Moved, not deleted: Git writes its objects read-only, and Windows
        # refuses to delete a read-only file
        (self.repository / ".git" / "objects").rename(self.directory / "removed objects")
        (self.repository / ".git" / "objects").mkdir()
        root = make_cache_entry(self.directory, installed[:12], self.repository.as_posix())
        listed = git("ls-remote", self.repository.as_posix(), "HEAD", cwd=self.directory)
        self.assertIn(published, listed, "the setup must leave HEAD readable")

        run = self.run_with_temporary_directory(root)

        self.assert_warns(run, installed, published)
        self.assertIn("could not fetch the history", run.stderr)

    def test_fails_open_when_the_published_version_cannot_be_read(self) -> None:
        # Stands for offline or an unreachable host: ls-remote fails the same way
        missing = (self.directory / "no such repo").as_posix()
        root = make_cache_entry(self.directory, "0123456789ab", missing)

        self.assert_fails_open(run_hook(root), "could not read HEAD")

    def test_fails_open_when_the_manifest_has_no_repository(self) -> None:
        root = make_cache_entry(self.directory, "0123456789ab", None)

        self.assert_fails_open(run_hook(root), "no repository")

    def test_fails_open_when_the_plugin_is_not_a_cached_install(self) -> None:
        # --plugin-dir loads the source directory in place, named after the plugin
        root = make_cache_entry(self.directory, "mission", self.repository.as_posix())

        self.assert_fails_open(run_hook(root), "not a cached install")


class MatcherTest(unittest.TestCase):
    """The hook runs on a new session and on /clear: the published version
    moves with each merge while a session stays open, and /clear is how a
    long-lived session starts its next mission (issue #194). SessionStart
    matcher values: startup, resume, clear, compact, fork; a matcher of
    letters and ``|`` only is a list of exact strings (Hooks reference,
    SessionStart and "Matcher patterns")."""

    def test_runs_on_startup_and_clear_only(self) -> None:
        (group,) = session_start_hooks()
        self.assertEqual(group["matcher"], "startup|clear")


if __name__ == "__main__":
    unittest.main()
