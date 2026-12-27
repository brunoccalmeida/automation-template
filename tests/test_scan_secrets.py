"""Tests for .github/scripts/scan-secrets.sh (#221, #223).

The script is template-owned and shared with every generated project (held
identical by tests/test_template.py), so the tests run this repository's copy.
Each test builds a throwaway Git repository and runs the script there through
sh with the gitleaks release the secret-scan job pins: the script reads log
lines that are not a documented interface, so a bump that changes them has to
fail here.

Run: python3 -m unittest discover -s tests -v
"""

import base64
import hashlib
import io
import os
import platform
import shutil
import subprocess
import tarfile
import tempfile
import unittest
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / ".github" / "scripts" / "scan-secrets.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "core-checks.yml"
SH = shutil.which("sh")
TIMEOUT_SECONDS = 60
# The release core-checks.yml installs, checked against the release's
# gitleaks_8.30.1_checksums.txt. Bump both together
GITLEAKS_VERSION = "8.30.1"
GITLEAKS_ARCHIVES = {
    ("Linux", "x86_64"): ("linux_x64.tar.gz", "551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb"),
    ("Darwin", "arm64"): ("darwin_arm64.tar.gz", "b40ab0ae55c505963e365f271a8d3846efbc170aa17f2607f13df610a9aeb6a5"),
    ("Windows", "AMD64"): ("windows_x64.zip", "d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e"),
}
# Fake, and split so that this file does not trip the scan it tests
FAKE_SECRET = "ghp_" + "x9Kq2LmZ7vRt4WbN8cYd3HfJ6gPs1QaTe5Uo"
INCOMPLETE = "scan-secrets: the scan is not complete"


def _gitleaks(directory: Path) -> Path:
    """Download the pinned gitleaks into directory and check its SHA-256."""
    key = (platform.system(), platform.machine())
    if key not in GITLEAKS_ARCHIVES:
        raise RuntimeError(f"no pinned gitleaks {GITLEAKS_VERSION} archive for {key}; add it from the release's checksums")
    suffix, sha256 = GITLEAKS_ARCHIVES[key]
    name = f"gitleaks_{GITLEAKS_VERSION}_{suffix}"
    url = f"https://github.com/gitleaks/gitleaks/releases/download/v{GITLEAKS_VERSION}/{name}"
    with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310 (a fixed https URL)
        content = response.read()
    actual = hashlib.sha256(content).hexdigest()
    if actual != sha256:
        raise RuntimeError(f"{name} SHA-256 is {actual}, expected {sha256}")
    if suffix.endswith(".zip"):
        binary = directory / "gitleaks.exe"
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            binary.write_bytes(archive.read("gitleaks.exe"))
    else:
        binary = directory / "gitleaks"
        with tarfile.open(fileobj=io.BytesIO(content)) as archive:
            binary.write_bytes(archive.extractfile("gitleaks").read())
    binary.chmod(0o755)
    return binary


class ScanSecretsTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # Fail, never skip, when sh or git is missing (the `test` contract)
        for tool in ("sh", "git"):
            if shutil.which(tool) is None:
                raise RuntimeError(f"{tool} not found on PATH; on Windows, put Git Bash on the PATH")
        tools = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tools.cleanup)
        cls.gitleaks = _gitleaks(Path(tools.name))

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.repository = self.tmp / "repository"
        self.repository.mkdir()
        # The machine's Git config stays out: a safe.directory = * there would
        # turn off the ownership check
        config = self.tmp / "gitconfig"
        config.touch()
        self.env = {**os.environ, "GIT_CONFIG_GLOBAL": str(config), "GIT_CONFIG_NOSYSTEM": "1"}
        self._git("init", "-q")
        for name, value in {
            "user.name": "test", "user.email": "test@example.invalid", "commit.gpgsign": "false", "core.autocrlf": "false",
        }.items():
            self._git("config", name, value)

    def _git(self, *args: str) -> str:
        result = subprocess.run(
            ["git", *args],
            cwd=self.repository, env=self.env, check=True, capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
        )
        return result.stdout.strip()

    def _commit(self, name: str, content: str) -> None:
        (self.repository / name).write_text(content, encoding="utf-8", newline="\n")
        self._git("add", "-A")
        self._git("commit", "-q", "-m", f"Change {name}")

    def _branches(self, *names: str) -> None:
        """Commit shared.txt on the current branch, then a change of its own on each new branch and on this one."""
        self._commit("shared.txt", "base\n")
        for name in names:
            self._git("switch", "-q", "-c", name)
            self._commit(f"{name}.txt", f"{name}\n")
            self._git("switch", "-q", "-")
        self._commit("ours.txt", "ours\n")

    def _merge_with_a_secret_in_the_conflict(self) -> None:
        self._commit("a.txt", "base\n")
        self._git("switch", "-q", "-c", "side")
        self._commit("a.txt", "theirs\n")
        self._git("switch", "-q", "-")
        self._commit("a.txt", "ours\n")
        # Exit 1: the conflict this needs
        with self.assertRaises(subprocess.CalledProcessError) as conflict:
            self._git("merge", "-q", "side")
        self.assertIn("CONFLICT (content)", conflict.exception.stdout)
        self._commit("a.txt", f"value: {FAKE_SECRET}\n")
        self.assertEqual(len(self._git("log", "-1", "--format=%P").split()), 2)

    def _scan(self, gitleaks: str | None = None, **env: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [SH, str(SCRIPT), gitleaks or self.gitleaks.as_posix()],
            cwd=self.repository, env={**self.env, **env}, capture_output=True, text=True, timeout=TIMEOUT_SECONDS,
        )

    def assertIncomplete(self, result: subprocess.CompletedProcess[str], cause: str) -> None:
        self.assertEqual(result.returncode, 1, f"passed without reading the history:\n{result.stdout}{result.stderr}")
        self.assertIn(INCOMPLETE, result.stderr)
        self.assertIn(cause, result.stderr)

    def assertOneLeak(self, result: subprocess.CompletedProcess[str], name: str) -> None:
        self.assertEqual(result.returncode, 1, f"missed the secret:\n{result.stdout}{result.stderr}")
        self.assertEqual(result.stdout.count("Finding:"), 1, result.stdout)
        self.assertIn(name, result.stdout)
        self.assertNotIn(FAKE_SECRET, result.stdout + result.stderr)
        self.assertNotIn(INCOMPLETE, result.stderr)

    def assertComplete(self, result: subprocess.CompletedProcess[str]) -> None:
        self.assertEqual(result.returncode, 0, f"rejected a clean history:\n{result.stdout}{result.stderr}")
        self.assertIn("no leaks found", result.stderr)
        self.assertNotIn(INCOMPLETE, result.stderr)

    def test_a_clean_history_passes(self) -> None:
        self._commit("a.txt", "one\n")
        self._commit("a.txt", "two\n")
        self.assertComplete(self._scan())

    def test_a_history_of_empty_commits_passes(self) -> None:
        # gitleaks counts 0 commits here, and nothing was missed
        self._git("commit", "-q", "--allow-empty", "-m", "Empty")
        result = self._scan()
        self.assertComplete(result)
        self.assertIn("0 commits scanned", result.stderr)

    def test_a_deleted_secret_fails_with_the_value_redacted(self) -> None:
        self._commit("a.txt", f"value: {FAKE_SECRET}\n")
        self._commit("a.txt", "clean\n")
        result = self._scan()
        self.assertEqual(result.returncode, 1, f"missed the secret:\n{result.stdout}{result.stderr}")
        self.assertIn("leaks found: 1", result.stderr)
        self.assertIn("a.txt", result.stdout)
        self.assertNotIn(FAKE_SECRET, result.stdout + result.stderr)
        self.assertNotIn(INCOMPLETE, result.stderr)

    def test_an_encoded_secret_fails_with_the_value_redacted(self) -> None:
        # gitleaks decodes base64, and its debug log prints what it decoded
        encoded = base64.b64encode(FAKE_SECRET.encode()).decode()
        self._commit("a.txt", f"value: {encoded}\n")
        result = self._scan()
        self.assertEqual(result.returncode, 1, f"missed the secret:\n{result.stdout}{result.stderr}")
        self.assertIn("leaks found: 1", result.stderr)
        self.assertNotIn(FAKE_SECRET, result.stdout + result.stderr)
        self.assertNotIn(encoded, result.stdout + result.stderr)

    def test_a_secret_in_a_conflict_resolution_fails(self) -> None:
        self._merge_with_a_secret_in_the_conflict()
        self.assertOneLeak(self._scan(), "a.txt")

    def test_a_secret_in_a_conflict_resolution_deleted_later_fails(self) -> None:
        self._merge_with_a_secret_in_the_conflict()
        self._commit("a.txt", "clean\n")
        self.assertOneLeak(self._scan(), "a.txt")

    def test_a_secret_added_to_a_merge_of_three_parents_fails(self) -> None:
        # Git skips these in the remerge format, so they have a scan of their own
        self._branches("one", "two")
        self._git("merge", "-q", "--no-edit", "one", "two")
        (self.repository / "added.txt").write_text(f"value: {FAKE_SECRET}\n", encoding="utf-8", newline="\n")
        self._git("add", "-A")
        self._git("commit", "-q", "--amend", "--no-edit")
        self.assertEqual(len(self._git("log", "-1", "--format=%P").split()), 3)
        self.assertOneLeak(self._scan(), "added.txt")

    def test_a_secret_older_than_a_merge_of_three_parents_fails(self) -> None:
        # In the remerge format git prints a warning among the diffs for each
        # of these merges, and gitleaks has to go on reading after it
        self._commit("a.txt", f"value: {FAKE_SECRET}\n")
        self._commit("a.txt", "clean\n")
        self._branches("one", "two")
        self._git("merge", "-q", "--no-edit", "one", "two")
        self.assertIn("Skipping remerge-diff", self._git("log", "-p", "--diff-merges=remerge", "-1"))
        self.assertOneLeak(self._scan(), "a.txt")

    def test_clean_merges_pass(self) -> None:
        self._branches("one", "two", "three")
        self._git("merge", "-q", "--no-edit", "one")
        self._git("merge", "-q", "--no-edit", "two", "three")
        self.assertComplete(self._scan())

    def test_an_ignored_finding_stays_ignored_after_a_merge(self) -> None:
        # .gitleaksignore names the commit: a scan that reported the finding
        # again under the merge commit would undo the triage
        self._commit("shared.txt", "base\n")
        self._git("switch", "-q", "-c", "side")
        self._commit("a.txt", f"value: {FAKE_SECRET}\n")
        commit = self._git("rev-parse", "HEAD")
        self._git("switch", "-q", "-")
        self._commit(".gitleaksignore", f"{commit}:a.txt:github-pat:1\n")
        self._git("merge", "-q", "--no-edit", "side")
        self.assertComplete(self._scan())

    def test_content_that_quotes_the_log_lines_passes(self) -> None:
        # The debug log prints decoded content, which must not count as a sign
        for sign in ("stderr is not empty", "command aborted"):
            self._commit("a.txt", base64.b64encode(f"{sign}, says the log".encode()).decode() + "\n")
        self.assertComplete(self._scan())

    def test_a_revision_that_does_not_exist_fails(self) -> None:
        # No commit yet, so HEAD names nothing
        self.assertIncomplete(self._scan(), "ambiguous argument 'HEAD'")

    def test_a_repository_of_another_user_fails(self) -> None:
        self._commit("a.txt", "one\n")
        # The switch Git's own tests use for its ownership check
        self.assertIncomplete(self._scan(GIT_TEST_ASSUME_DIFFERENT_OWNER="1"), "dubious ownership")

    def test_an_object_missing_halfway_fails(self) -> None:
        self._commit("old.txt", "old\n")
        blob = self._git("rev-parse", "HEAD:old.txt")
        self._commit("new.txt", "new\n")
        path = self.repository / ".git" / "objects" / blob[:2] / blob[2:]
        path.chmod(0o644)
        path.unlink()
        self.assertIn("new.txt", self._git("log", "-p", "-1"), "the newest commit should still be readable")
        self.assertIncomplete(self._scan(), blob)

    def test_a_warning_from_a_git_that_succeeds_fails(self) -> None:
        # gitleaks stops reading at the first line it does not know, so the
        # commits after it may go unseen even though git exits 0
        self._commit(".gitattributes", "*.enc diff=noisy\n")
        self._git("config", "diff.noisy.textconv", "echo noisy-warning >&2; cat")
        self._commit("a.enc", "one\n")
        self._git("log", "-p")
        self.assertIncomplete(self._scan(), "noisy-warning")

    def test_a_git_that_dies_without_a_message_fails(self) -> None:
        self._commit("a.txt", "one\n")
        shim = self.tmp / "shim"
        shim.mkdir()
        if os.name == "nt":
            (shim / "git.cmd").write_text("@exit /b 128\n", encoding="utf-8")
        else:
            (shim / "git").write_text("#!/bin/sh\nexit 128\n", encoding="utf-8")
            (shim / "git").chmod(0o755)
        self.assertIncomplete(self._scan(PATH=f"{shim}{os.pathsep}{os.environ['PATH']}"), "exit status 128")

    def test_a_missing_gitleaks_fails(self) -> None:
        self._commit("a.txt", "one\n")
        result = self._scan(gitleaks="./no-such-gitleaks")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no-such-gitleaks", result.stderr)

    def test_the_job_runs_the_script_with_the_release_tested_here(self) -> None:
        workflow = WORKFLOW.read_text(encoding="utf-8")
        self.assertIn('run: sh .github/scripts/scan-secrets.sh "$RUNNER_TEMP/gitleaks"\n', workflow)
        self.assertIn(f"GITLEAKS_VERSION: {GITLEAKS_VERSION}\n", workflow)
        self.assertIn(f"GITLEAKS_SHA256: {GITLEAKS_ARCHIVES['Linux', 'x86_64'][1]}\n", workflow)


if __name__ == "__main__":
    unittest.main()
