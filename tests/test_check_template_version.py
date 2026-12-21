"""Tests for the mission plugin hook that warns when the project is behind its template.

Each test runs the command exactly as plugins/mission/hooks/hooks.json
declares it, through ``sh -c`` with ``CLAUDE_PLUGIN_ROOT`` and
``CLAUDE_PROJECT_DIR`` exported, the way Claude Code runs a shell-form plugin
hook (Hooks reference, "Exec form and shell form").

The template is a local git repository with release tags, so the latest
release is under the test's control and nothing reaches the network. A
``gh:`` source is redirected to it with git's ``url.<base>.insteadOf``.

Run: python3 -m unittest discover -s tests -v
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).resolve().parent.parent
PLUGIN_ROOT = REPOSITORY_ROOT / "plugins" / "mission"
HOOKS_FILE = PLUGIN_ROOT / "hooks" / "hooks.json"
SCRIPT = "check-template-version.sh"
SH = shutil.which("sh")
GIT = shutil.which("git")
COPIER = shutil.which("copier")
TIMEOUT_SECONDS = 120
SOURCES = ("startup", "clear")
GH_SOURCE = "gh:someone/some-template"
GH_URL = "https://github.com/someone/some-template"


def setUpModule() -> None:
    """Fail, never skip, when a tool the tests need is missing."""
    missing = [name for name, path in (("sh", SH), ("git", GIT), ("copier", COPIER)) if path is None]
    if missing:
        raise RuntimeError(f"not found on PATH: {', '.join(missing)}; the hook tests run the hooks through them")


def hook_groups() -> list[tuple[str, dict]]:
    """(matcher, handler) of each SessionStart handler that runs the script."""
    config = json.loads(HOOKS_FILE.read_text(encoding="utf-8"))
    return [
        (group["matcher"], handler)
        for group in config["hooks"]["SessionStart"]
        for handler in group["hooks"]
        if SCRIPT in handler["command"]
    ]


def git(*args: str, cwd: Path) -> None:
    identity = ("-c", "user.name=test", "-c", "user.email=test@example.invalid", "-c", "commit.gpgsign=false", "-c", "tag.gpgsign=false")
    subprocess.run([GIT, *identity, *args], cwd=cwd, capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=True)


def make_template(directory: Path, *tags: str) -> Path:
    template = directory / "template"
    template.mkdir()
    git("init", "--quiet", cwd=template)
    git("commit", "--quiet", "--allow-empty", "-m", "release", cwd=template)
    for tag in tags:
        git("tag", tag, cwd=template)
    return template


def run_hook(project: Path, source: str = "startup", env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    ((_, handler),) = hook_groups()
    hook_input = {"session_id": "s1", "cwd": str(project), "hook_event_name": "SessionStart", "source": source}
    return subprocess.run(
        [SH, "-c", handler["command"]],
        input=json.dumps(hook_input),
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={
            **os.environ,
            "CLAUDE_PLUGIN_ROOT": PLUGIN_ROOT.as_posix(),
            "CLAUDE_PROJECT_DIR": project.as_posix(),
            **(env or {}),
        },
        timeout=TIMEOUT_SECONDS,
        check=False,
    )


class CheckTemplateVersionTest(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = Path(tempfile.mkdtemp(prefix="template-version-"))
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        # A space in the path proves the command keeps it one argument
        self.project = self.directory / "my project"
        self.project.mkdir()

    def answers(self, commit: str | None, source: str | None, newline: str = "\n") -> None:
        lines = ["# Changes here will be overwritten by Copier; NEVER EDIT MANUALLY"]
        lines += [f"_commit: {commit}"] if commit is not None else []
        lines += [f"_src_path: {source}"] if source is not None else []
        lines += ["project_name: Demo", ""]
        (self.project / ".copier-answers.yml").write_text("\n".join(lines), encoding="utf-8", newline=newline)

    def assert_silent(self, run: subprocess.CompletedProcess) -> None:
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(run.stdout.strip(), "", "nothing may reach the user or Claude's context")

    def assert_skips(self, run: subprocess.CompletedProcess, reason: str) -> None:
        self.assert_silent(run)
        # The specific reason, so an earlier exit cannot pass for this one
        self.assertIn(reason, run.stderr, "failing open must say why on stderr")
        self.assertIn("skipping", run.stderr)

    def assert_warns(self, run: subprocess.CompletedProcess, current: str, latest: str) -> tuple[str, str]:
        """The warning reaches the user and Claude; returns both texts."""
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertNotEqual(run.stdout.strip(), "", f"no warning printed; stderr: {run.stderr}")
        output = json.loads(run.stdout)
        self.assertEqual(set(output), {"systemMessage", "hookSpecificOutput"})
        specific = output["hookSpecificOutput"]
        self.assertEqual(set(specific), {"hookEventName", "additionalContext"})
        self.assertEqual(specific["hookEventName"], "SessionStart")
        texts = (output["systemMessage"], specific["additionalContext"])
        for text in texts:
            self.assertIn(f"{current},", text)
            self.assertIn(f"{latest}.", text)
            self.assertIn("copier update", text)
        return texts

    def test_a_generated_project_is_warned_only_once_a_newer_release_exists(self) -> None:
        # The answers file is the one Copier writes, not a hand-made copy
        template = self.directory / "template"
        shutil.copytree(REPOSITORY_ROOT / "template", template / "template")
        shutil.copy(REPOSITORY_ROOT / "copier.yml", template)
        git("init", "--quiet", cwd=template)
        git("add", "-A", cwd=template)
        git("commit", "--quiet", "-m", "v1", cwd=template)
        git("tag", "v1.0.0", cwd=template)
        generated = self.directory / "generated"
        subprocess.run(
            [COPIER, "copy", "--defaults", "--data", "project_name=Demo", template.as_posix(), str(generated)],
            capture_output=True, text=True, timeout=TIMEOUT_SECONDS, check=True,
        )

        current = run_hook(generated)
        git("tag", "v1.1.0", cwd=template)
        behind = run_hook(generated)

        self.assert_silent(current)
        self.assertEqual(current.stderr, "", "a current project was compared, not skipped")
        self.assert_warns(behind, "v1.0.0", "v1.1.0")

    def test_warns_on_startup_and_on_clear(self) -> None:
        self.answers("v1.0.1", make_template(self.directory, "v1.0.1", "v2.2.0").as_posix())

        for source in SOURCES:
            with self.subTest(source=source):
                self.assert_warns(run_hook(self.project, source), "v1.0.1", "v2.2.0")

    def test_expands_the_gh_shortcut_and_links_the_release_notes(self) -> None:
        # Copier stores the shortcut as typed (Copier 9.19.1 source,
        # _template.py); git knows only the URL it stands for
        template = make_template(self.directory, "v1.0.0", "v1.1.0")
        redirect = {
            "GIT_CONFIG_COUNT": "1",
            "GIT_CONFIG_KEY_0": f"url.{template.as_posix()}.insteadOf",
            "GIT_CONFIG_VALUE_0": f"{GH_URL}.git",
        }
        for source in (GH_SOURCE, f"{GH_URL}.git", GH_URL):
            with self.subTest(source=source):
                self.answers("v1.0.0", source)

                for text in self.assert_warns(run_hook(self.project, env=redirect), "v1.0.0", "v1.1.0"):
                    self.assertIn(f"{GH_URL}/releases", text)

    def test_reads_quoted_values_and_crlf(self) -> None:
        template = make_template(self.directory, "v1.0.0", "v1.1.0")
        self.answers("'v1.0.0'", f'"{template.as_posix()}"', newline="\r\n")

        self.assert_warns(run_hook(self.project), "v1.0.0", "v1.1.0")

    def test_compares_versions_as_numbers(self) -> None:
        self.answers("v1.9.0", make_template(self.directory, "v1.9.0", "v1.10.0", "v1.2.0").as_posix())

        self.assert_warns(run_hook(self.project), "v1.9.0", "v1.10.0")

    def test_ignores_pre_releases_and_other_tags(self) -> None:
        # copier update leaves pre-releases out too, without --prereleases
        template = make_template(self.directory, "v1.0.0", "v2.0.0-rc.1", "v3.0.0a1", "nightly", "v9")
        self.answers("v1.0.0", template.as_posix())

        run = run_hook(self.project)

        self.assert_silent(run)
        self.assertEqual(run.stderr, "")

    def test_is_silent_when_the_project_is_ahead_of_the_latest_release(self) -> None:
        self.answers("v2.0.0", make_template(self.directory, "v1.0.0").as_posix())

        run = run_hook(self.project)

        self.assert_silent(run)
        self.assertEqual(run.stderr, "")

    def test_skips_a_project_not_generated_with_copier(self) -> None:
        self.assert_skips(run_hook(self.project), "no .copier-answers.yml")

    def test_skips_a_project_rendered_from_an_untagged_commit(self) -> None:
        # git describe's form for a commit after a tag, and its --always form
        template = make_template(self.directory, "v1.0.0", "v2.0.0").as_posix()
        for commit in ("v1.0.0-3-g1998ccc", "1998ccc", None):
            with self.subTest(commit=commit):
                self.answers(commit, template)

                self.assert_skips(run_hook(self.project), "_commit is not a release tag")

    def test_skips_when_the_answers_name_no_source(self) -> None:
        self.answers("v1.0.0", None)

        self.assert_skips(run_hook(self.project), "no _src_path")

    def test_skips_when_the_template_cannot_be_read(self) -> None:
        # Stands for offline or an unreachable host: ls-remote fails the same way
        self.answers("v1.0.0", (self.directory / "missing").as_posix())

        self.assert_skips(run_hook(self.project), "could not read the tags")

    def test_skips_when_git_is_missing(self) -> None:
        self.answers("v1.0.0", make_template(self.directory, "v1.0.0", "v2.0.0").as_posix())
        # A PATH with the shell tools and no git, wherever git is installed
        tools = self.directory / "tools"
        tools.mkdir()
        for tool in ("sh", "tr", "sed", "awk", "grep"):
            (tools / tool).write_text(f'#!/bin/sh\nPATH=$REAL_PATH exec {tool} "$@"\n', encoding="utf-8", newline="\n")
            (tools / tool).chmod(0o755)
        ((_, handler),) = hook_groups()
        script = 'REAL_PATH=$PATH; export REAL_PATH; PATH=$(cd "$TOOLS" && pwd); ' + handler["command"].replace("sh ", ". ", 1)
        run = subprocess.run(
            [SH, "-c", script],
            capture_output=True, text=True, encoding="utf-8", timeout=TIMEOUT_SECONDS, check=False,
            env={
                **os.environ,
                "TOOLS": tools.as_posix(),
                "CLAUDE_PLUGIN_ROOT": PLUGIN_ROOT.as_posix(),
                "CLAUDE_PROJECT_DIR": self.project.as_posix(),
            },
        )

        self.assert_skips(run, "git not found")


class HandlerTest(unittest.TestCase):
    def test_runs_on_startup_and_clear_with_a_short_timeout(self) -> None:
        # The first prompt waits for the hook (Hooks reference, SessionStart),
        # whose default limit is 600 seconds
        ((matcher, handler),) = hook_groups()
        self.assertEqual(matcher, "startup|clear")
        self.assertEqual(handler["timeout"], 10)


if __name__ == "__main__":
    unittest.main()
