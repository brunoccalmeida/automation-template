"""Tests that the version hooks never ask for a credential (issue #214).

Both SessionStart hooks run ``git ls-remote`` while the first prompt waits.
A local HTTP server answers 401 without the right credential, as a private
repository does, and stand-ins for the programs git may ask record each call
instead of opening a window:

- a credential helper that behaves as Git Credential Manager does: it gives a
  stored credential without asking, and without one it asks, unless
  ``GCM_INTERACTIVE`` is ``false``, which makes it fail (GCM docs,
  environment.md, "GCM_INTERACTIVE");
- an askpass program, which git runs before it tries the terminal
  (gitcredentials, "Requesting credentials"), so ``GIT_TERMINAL_PROMPT=0``
  does not stop it.

Run: python3 -m unittest discover -s tests -v
"""

import base64
import functools
import http.server
import json
import shutil
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

import test_check_plugin_version as plugin_version
import test_check_template_version as template_version

USER, PASSWORD = "someone", "stored-token"
AUTHORIZATION = "Basic " + base64.b64encode(f"{USER}:{PASSWORD}".encode()).decode()
HOOK_TIMEOUT_SECONDS = 10


def setUpModule() -> None:
    plugin_version.setUpModule()


class PrivateRepositoryHandler(http.server.SimpleHTTPRequestHandler):
    """Serves a bare repository over git's dumb HTTP protocol, behind a login."""

    # When true, only the objects ask for the login: HEAD can be read, the
    # history cannot
    public_refs = False
    # When set, only the first read of the refs (ls-remote) is answered; the
    # next one (the fetch) waits for this event
    stall: threading.Event | None = None
    refs_reads = 0

    def do_GET(self) -> None:
        if self.stall is not None and "/info/refs" in self.path:
            type(self).refs_reads += 1
            if self.refs_reads > 1:
                self.stall.wait(3 * HOOK_TIMEOUT_SECONDS)
                return
        public = self.public_refs and "/objects/" not in self.path
        if public or self.headers.get("Authorization") == AUTHORIZATION:
            super().do_GET()
            return
        self.send_response(401)
        self.send_header("WWW-Authenticate", 'Basic realm="private"')
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args: object) -> None:
        pass


class VersionHooksCredentialsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.directory = Path(tempfile.mkdtemp(prefix="version-credentials-"))
        self.addCleanup(shutil.rmtree, self.directory, ignore_errors=True)
        self.prompts = self.directory / "prompts.log"

        template = template_version.make_template(self.directory, "v1.0.0", "v1.1.0")
        served = self.directory / "served"
        served.mkdir()
        template_version.git("clone", "--quiet", "--bare", template.as_posix(), "private.git", cwd=served)
        template_version.git("update-server-info", cwd=served / "private.git")
        handler = functools.partial(PrivateRepositoryHandler, directory=str(served))
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/private.git"

        self.plugin_root = plugin_version.make_cache_entry(self.directory, "0123456789ab", url)
        self.project = self.directory / "project"
        self.project.mkdir()
        (self.project / ".copier-answers.yml").write_text(f"_commit: v1.0.0\n_src_path: {url}\n", encoding="utf-8")
        self.hooks = {
            "could not read HEAD": lambda env: plugin_version.run_hook(self.plugin_root, env=env),
            "could not read the tags": lambda env: template_version.run_hook(self.project, env=env),
        }

    def script(self, name: str, body: str) -> str:
        path = self.directory / name
        path.write_text(f"#!/bin/sh\n{body}", encoding="utf-8", newline="\n")
        path.chmod(0o755)
        return path.as_posix()

    def git_environment(self, stored: bool, askpass_config: bool = False) -> dict[str, str]:
        """Only the stand-ins: no credential helper or askpass of this machine."""
        answer = f"printf 'username={USER}\\npassword={PASSWORD}\\n'"
        ask = f"echo 'helper window' >>'{self.prompts.as_posix()}'"
        refuse = "echo 'fatal: Cannot prompt because user interactivity has been disabled.' >&2; exit 1"
        helper = self.script(
            "helper.sh",
            f'[ "$1" = get ] || exit 0\n{answer if stored else f"""if [ "$GCM_INTERACTIVE" = false ]; then {refuse}; fi; {ask}"""}\n',
        )
        config = f"[credential]\n\thelper = \"!sh '{helper}'\"\n"
        if askpass_config:
            config += f'[core]\n\taskPass = "{self.askpass()}"\n'
        global_config = self.directory / "gitconfig"
        global_config.write_text(config, encoding="utf-8", newline="\n")
        return {
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_CONFIG_GLOBAL": global_config.as_posix(),
            # Asking is allowed unless the hook itself forbids it, whatever
            # the machine running the tests exports
            "GIT_TERMINAL_PROMPT": "1",
            "GCM_INTERACTIVE": "true",
        }

    def askpass(self) -> str:
        return self.script("askpass.sh", f"echo 'askpass window' >>'{self.prompts.as_posix()}'\necho wrong\n")

    def assert_skips_without_a_prompt(self, env: dict[str, str]) -> None:
        for reason, run_hook in self.hooks.items():
            with self.subTest(hook=reason):
                self.prompts.write_text("", encoding="utf-8")
                started = time.monotonic()

                run = run_hook(env)

                elapsed = time.monotonic() - started
                self.assertEqual(self.prompts.read_text(encoding="utf-8"), "", "the hook asked for a credential")
                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertEqual(run.stdout.strip(), "", "nothing may reach the user or Claude's context")
                self.assertIn(reason, run.stderr)
                self.assertIn("terminal prompts disabled", run.stderr, "git's own reason must reach stderr")
                self.assertLess(elapsed, HOOK_TIMEOUT_SECONDS)

    def test_a_credential_helper_without_a_credential_opens_no_window(self) -> None:
        self.assert_skips_without_a_prompt(self.git_environment(stored=False))

    def test_no_askpass_program_runs(self) -> None:
        # The three places git takes an askpass program from
        for name in ("GIT_ASKPASS", "SSH_ASKPASS"):
            with self.subTest(source=name):
                self.assert_skips_without_a_prompt({**self.git_environment(stored=False), name: self.askpass()})
        with self.subTest(source="core.askPass"):
            self.assert_skips_without_a_prompt(self.git_environment(stored=False, askpass_config=True))

    def test_fetching_the_history_opens_no_window(self) -> None:
        # The plugin's hook fetches after ls-remote, and that asks on its own
        environments = {
            "helper": self.git_environment(stored=False),
            "askpass": {**self.git_environment(stored=False), "GIT_ASKPASS": self.askpass()},
        }
        with mock.patch.object(PrivateRepositoryHandler, "public_refs", True):
            for source, env in environments.items():
                with self.subTest(source=source):
                    self.prompts.write_text("", encoding="utf-8")

                    run = plugin_version.run_hook(self.plugin_root, env=env)

                    self.assertEqual(self.prompts.read_text(encoding="utf-8"), "", "the hook asked for a credential")
                    self.assertEqual(run.returncode, 0, run.stderr)
                    self.assertIn("could not fetch the history", run.stderr)
                    self.assertIn("systemMessage", json.loads(run.stdout))

    def test_a_stalled_fetch_still_warns_before_the_timeout(self) -> None:
        # Past its timeout the hook is killed and an outdated plugin goes unsaid
        release = threading.Event()
        self.addCleanup(release.set)
        with mock.patch.multiple(PrivateRepositoryHandler, public_refs=True, stall=release, refs_reads=0):
            started = time.monotonic()

            run = plugin_version.run_hook(self.plugin_root, env=self.git_environment(stored=False))

            elapsed = time.monotonic() - started
            self.assertGreater(PrivateRepositoryHandler.refs_reads, 1, "the fetch never reached the server")
        self.assertLess(elapsed, HOOK_TIMEOUT_SECONDS)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertIn("could not fetch the history", run.stderr)
        self.assertIn("systemMessage", json.loads(run.stdout))

    def test_a_stored_credential_still_reads_a_private_repository(self) -> None:
        for reason, run_hook in self.hooks.items():
            with self.subTest(hook=reason):
                run = run_hook(self.git_environment(stored=True))

                self.assertEqual(run.returncode, 0, run.stderr)
                self.assertNotEqual(run.stdout.strip(), "", f"no warning printed; stderr: {run.stderr}")
                self.assertIn("systemMessage", json.loads(run.stdout))


if __name__ == "__main__":
    unittest.main()
