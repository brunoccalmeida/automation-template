"""Tests for the script that reads a batch of Dependabot pull requests (#209).

``ship-dependabot`` merges several pull requests on one approval, so the three
cases that need an approval of their own (a major version, a commit that is not
Dependabot's, a version that changed after the approval) are decided by
``scripts/dependabot-batch.sh``, not by the model's reading.

The script runs with the real ``gh``, whose ``--jq`` does the parsing, against a
local server that plays the GitHub API (no network, no account). The commit
messages follow the ones of supabase-app-hardening#181 to #186 and the formats
in dependabot-core's ``message_builder.rb``.

Run: python3 -m unittest discover -s tests -v
"""

import http.server
import json
import os
import shutil
import subprocess
import tempfile
import threading
import unittest
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

SCRIPT = Path(__file__).resolve().parent.parent / "plugins" / "mission" / "scripts" / "dependabot-batch.sh"
SH = shutil.which("sh")
GH = shutil.which("gh")
TIMEOUT_SECONDS = 60
# What Dependabot adds under the release notes, shortened from
# playwright-nextjs-e2e-ci#145: it names vulnerabilities in every update
FOOTER = (
    "\n\n[![Dependabot compatibility score](https://dependabot-badges.githubapp.com/x)]"
    "(https://docs.github.com/en/github/managing-security-vulnerabilities/about-dependabot-security-updates)"
    "\n\nDependabot will resolve any conflicts with this PR as long as you don't alter it yourself."
    "\n\nYou can disable automated security fix PRs for this repo from the [Security Alerts page](https://x)."
)
# Sends the script's calls to the local server; everything else is the real gh
SHIM = """\
#!/bin/sh
for arg do
  shift
  case "$arg" in
    'repos/{owner}/{repo}/'*) arg="$FAKE_API/${arg#'repos/{owner}/{repo}/'}" ;;
  esac
  set -- "$@" "$arg"
done
exec "$REAL_GH" "$@"
"""


def setUpModule() -> None:
    """Fail, never skip, when a tool is missing (see the ``test`` contract)."""
    missing = [name for name, path in (("sh", SH), ("gh", GH)) if path is None]
    if missing:
        raise RuntimeError(f"not found on PATH: {', '.join(missing)}")


def metadata(*names: str, update_type: str = "semver-minor", version: str = "0.0.1") -> str:
    entries = "".join(
        f'- dependency-name: "{name}"\n  dependency-version: {version}\n'
        f"  dependency-type: direct:production\n  update-type: version-update:{update_type}\n"
        for name in names
    )
    return f"\n\n---\nupdated-dependencies:\n{entries}...\n\nSigned-off-by: dependabot[bot] <support@github.com>"


def single(name: str, old: str, new: str, **meta: str) -> str:
    return (
        f"build(deps): Bump {name} from {old} to {new}\n\n"
        f"Bumps [{name}](https://github.com/o/{name}) from {old} to {new}.\n"
        f"- [Release notes](https://github.com/o/{name}/releases)" + metadata(name, **meta)
    )


def group(*updates: tuple[str, str, str], **meta: str) -> str:
    lines = "".join(
        f"\n\nUpdates `{name}` from {old} to {new}\n- [Commits](https://github.com/o/r/commits)"
        for name, old, new in updates
    )
    return (
        f"ci(deps): Bump the all group with {len(updates)} updates\n\n"
        f"Bumps the all group with {len(updates)} updates in the / directory: [a](https://x) and [b](https://y).\n"
        + lines
        + metadata(*(name for name, _, _ in updates), **meta)
    )


def commit(message: str, sha: str = "a" * 40, login: str | None = "dependabot[bot]", verified: bool = True) -> dict:
    return {
        "sha": sha,
        "author": {"login": login} if login else None,
        "commit": {"message": message, "verification": {"verified": verified}},
    }


class BatchTest(unittest.TestCase):
    def setUp(self) -> None:
        self.pulls: list[dict] = []
        self.commits: dict[int, list[dict]] = {}
        self.gates: dict[str, list[dict]] = {}
        self.broken: set[str] = set()
        self.directory = Path(tempfile.mkdtemp(prefix="batch "))
        self.addCleanup(shutil.rmtree, self.directory)
        test = self

        class Api(http.server.BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                url = urlsplit(self.path)
                answer = None if url.path in test.broken else test.answer(url.path, parse_qs(url.query))
                body = json.dumps(answer).encode()
                self.send_response(200 if answer is not None else 500)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args: object) -> None:
                pass

        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Api)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        shim = self.directory / "bin" / "gh"
        shim.parent.mkdir()
        shim.write_text(SHIM, encoding="utf-8", newline="\n")
        shim.chmod(0o755)
        self.env = {
            **os.environ,
            "PATH": f"{shim.parent}{os.pathsep}{os.environ['PATH']}",
            "REAL_GH": Path(GH).as_posix(),
            "FAKE_API": f"http://127.0.0.1:{server.server_port}",
            "GH_TOKEN": "not-a-token",
            "GH_CONFIG_DIR": str(self.directory / "config"),
            "GH_NO_UPDATE_NOTIFIER": "1",
        }

    def answer(self, path: str, query: dict) -> object:
        parts = path.strip("/").split("/")
        if parts == ["pulls"]:
            return [pull for pull in self.pulls if [pull["base"]["ref"]] == query["base"]]
        if parts[0] == "pulls" and len(parts) == 2:
            return next(pull for pull in self.pulls if pull["number"] == int(parts[1]))
        if parts[0] == "pulls" and parts[2] == "commits":
            return self.commits[int(parts[1])]
        if parts[0] == "commits" and parts[2] == "check-runs" and query["check_name"] == ["all green"]:
            return {"check_runs": self.gates.get(parts[1], [])}
        return None

    def add(
        self, number: int, *commits: dict, body: str = "", login: str = "dependabot[bot]", base: str = "trunk"
    ) -> None:
        self.commits[number] = list(commits)
        self.pulls.append(
            {
                "number": number,
                "title": commits[0]["commit"]["message"].split("\n")[0],
                "body": body,
                "user": {"login": login},
                "base": {"ref": base},
            }
        )

    def script(self, *args: str) -> subprocess.CompletedProcess:
        return subprocess.run(
            [SH, SCRIPT.as_posix(), *args],
            capture_output=True,
            text=True,
            encoding="utf-8",
            env=self.env,
            timeout=TIMEOUT_SECONDS,
            check=False,
        )

    def listed(self) -> list[str]:
        run = self.script("list", "trunk", "all green")
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout.splitlines()

    def approve(self) -> str:
        """The batch as listed now, saved as the table the user approves."""
        path = self.directory / "batch.txt"
        path.write_text("\n".join(self.listed()) + "\n", encoding="utf-8", newline="\n")
        return path.as_posix()

    def assert_stops(self, run: subprocess.CompletedProcess, *stops: str) -> None:
        found = [line.split("\t", 2)[2] for line in run.stdout.splitlines() if line.split("\t")[1] == "stop"]
        self.assertEqual(found, list(stops), run.stderr)
        self.assertEqual(run.returncode, 1 if stops else 0, run.stderr)

    def check_new(self, *commits: dict) -> subprocess.CompletedProcess:
        self.add(7, *commits)
        return self.script("check", self.approve(), "7")


class ListTest(BatchTest):
    def test_describes_each_dependabot_pull_request(self) -> None:
        self.add(7, commit(single("wrangler", "4.172.1", "4.173.1"), sha="b" * 40))
        self.gates["b" * 40] = [{"status": "completed", "conclusion": "failure"}]
        self.assertEqual(
            self.listed(),
            [
                "#7\ttitle\tbuild(deps): Bump wrangler from 4.172.1 to 4.173.1",
                f"#7\thead\t{'b' * 40}",
                "#7\tupdate\twrangler 4.172.1 -> 4.173.1",
                "#7\tgate\tfailure",
            ],
        )

    def test_leaves_out_other_authors_and_other_branches(self) -> None:
        self.add(7, commit(single("a", "1.0.0", "1.1.0")))
        self.add(8, commit(single("b", "1.0.0", "1.1.0")), login="someone")
        self.add(9, commit(single("c", "1.0.0", "1.1.0")), base="release")
        self.assertEqual({line.split("\t")[0] for line in self.listed()}, {"#7"})

    def test_an_unfinished_gate_is_pending(self) -> None:
        self.add(7, commit(single("a", "1.0.0", "1.1.0")))
        self.gates["a" * 40] = [{"status": "in_progress", "conclusion": None}]
        self.assertIn("#7\tgate\tpending", self.listed())

    def test_names_a_vulnerability_only_the_body_mentions(self) -> None:
        # supabase-app-hardening#181: nothing in the title said it
        self.add(7, commit(single("a", "1.0.0", "1.1.0")), body="addresses GHSA-r4rr-x8p7-qv2x and CVE-2026-1234")
        self.add(8, commit(single("b", "1.0.0", "1.1.0")), body="fixes a Vulnerability in the parser")
        self.add(9, commit(single("c", "1.0.0", "1.1.0")), body="faster" + FOOTER)
        # A group has no compatibility score
        self.add(10, commit(single("d", "1.0.0", "1.1.0")), body="faster" + FOOTER.split(")", 2)[2])
        security = [line for line in self.listed() if "\tsecurity\t" in line]
        self.assertEqual(
            security,
            [
                "#7\tsecurity\tCVE-2026-1234, GHSA-r4rr-x8p7-qv2x",
                "#8\tsecurity\tno advisory ID, but the text speaks of a vulnerability or a security fix",
            ],
        )

    def test_says_when_the_notes_were_cut(self) -> None:
        self.add(7, commit(single("a", "1.0.0", "1.1.0")), body="<p>... (truncated)</p>")
        self.assertIn("#7\tnotes\tcut short in the pull request; read them at the source", self.listed())

    def test_no_open_pull_request_prints_nothing(self) -> None:
        self.assertEqual(self.listed(), [])

    def test_a_failed_read_prints_no_partial_list(self) -> None:
        self.add(7, commit(single("a", "1.0.0", "1.1.0")))
        self.add(8, commit(single("b", "1.0.0", "1.1.0")))
        for path in ("/pulls", "/pulls/8", "/pulls/8/commits", f"/commits/{'a' * 40}/check-runs"):
            with self.subTest(path=path):
                self.broken = {path}
                run = self.script("list", "trunk", "all green")
                self.assertEqual((run.returncode, run.stdout), (2, ""), run.stderr)
                self.assertIn("could not read", run.stderr)


class CheckTest(BatchTest):
    def test_an_approved_update_passes_and_names_the_head(self) -> None:
        run = self.check_new(commit(single("a", "1.0.0", "1.1.0")))
        self.assert_stops(run)
        self.assertIn(f"#7\thead\t{'a' * 40}", run.stdout.splitlines())

    def test_versions_without_a_major_change_pass(self) -> None:
        for old, new in (("v5.0.0", "5.1.0"), ("0.8.1", "0.9.2"), ("17-jre", "17.1-jre"), ("5", "5.1")):
            with self.subTest(old=old, new=new):
                self.pulls.clear()
                self.assert_stops(self.check_new(commit(single("a", old, new))))

    def test_stops_on_a_major_version(self) -> None:
        for old, new in (("5.2.0", "6.3.1"), ("v5.0.0", "6.0.0"), ("4", "7"), ("9.1.0", "10.0.0"), ("10.1.0", "11.0.0")):
            with self.subTest(old=old, new=new):
                self.pulls.clear()
                self.assert_stops(self.check_new(commit(single("a", old, new))), f"major version: a {old} -> {new}")

    def test_stops_on_a_major_version_inside_a_group(self) -> None:
        run = self.check_new(commit(group(("a", "1.0.0", "1.1.0"), ("@s/b", "1.9.0", "2.0.0"))))
        self.assert_stops(run, "major version: @s/b 1.9.0 -> 2.0.0")

    def test_stops_when_only_the_metadata_says_major(self) -> None:
        run = self.check_new(commit(single("a", "1.0.0", "1.1.0", update_type="semver-major")))
        self.assert_stops(run, f"major version, by Dependabot's metadata (at {'a' * 40})")

    def test_stops_on_a_version_it_cannot_compare(self) -> None:
        for old, new in (("`915412f`", "`536ab0c`"), ("latest", "1.0.0"), ("1.0.0", "latest")):
            with self.subTest(old=old, new=new):
                self.pulls.clear()
                self.assert_stops(
                    self.check_new(commit(single("a", old, new))), f"version not comparable: a {old} -> {new}"
                )

    def test_stops_when_the_message_does_not_state_every_version(self) -> None:
        stated = f"Dependabot's message does not state every version (at {'a' * 40})"
        requirement = (
            "build(deps-dev): update black requirement from <26.0.0,>=25.12.0 to >=25.12.0,<27.0.0\n\n"
            "Updates the requirements on [black](https://x) to permit the latest version." + metadata("black")
        )
        incomplete = single("a", "1.0.0", "1.1.0").split("\n\n---\n")[0] + metadata("a", "b")
        for name, message in (("requirement", requirement), ("incomplete", incomplete)):
            with self.subTest(message=name):
                self.pulls.clear()
                self.assert_stops(self.check_new(commit(message)), stated)

    def test_a_removed_dependency_is_listed(self) -> None:
        message = group(("a", "1.0.0", "1.1.0")).split("\n\n---\n")[0] + "\n\nRemoves `b`" + metadata("a", "b")
        run = self.check_new(commit(message))
        self.assert_stops(run)
        self.assertIn("#7\tupdate\tb removed", self.listed())

    def test_stops_on_a_commit_that_is_not_dependabots(self) -> None:
        bump = commit(single("a", "1.0.0", "1.1.0"))
        for name, other in (
            ("a person", commit("fix: allow it\n\nWhy", sha="c" * 40, login="someone")),
            ("no account", commit("fix: allow it", sha="c" * 40, login=None)),
            # Anyone can write Dependabot's address in a commit; the signature
            # is what says it is Dependabot's
            ("not signed", commit("fix: allow it", sha="c" * 40, verified=False)),
        ):
            with self.subTest(author=name):
                self.pulls.clear()
                run = self.check_new(bump, other)
                self.assert_stops(run, f"commit not from Dependabot: {'c' * 40} fix: allow it")
                self.assertIn(f"#7\thead\t{'c' * 40}", run.stdout.splitlines())

    def test_stops_on_a_commit_with_an_empty_message(self) -> None:
        # From gojq 0.12.20 (gh 2.107.0) on, splitting an empty text gives no item
        run = self.check_new(commit(single("a", "1.0.0", "1.1.0")), commit("", sha="c" * 40, login="someone"))
        self.assert_stops(run, f"commit not from Dependabot: {'c' * 40} ")

    def test_versions_come_from_dependabots_commits_only(self) -> None:
        ours = commit("Updates `a` from 1.0.0 to 1.1.0", sha="c" * 40, login="someone")
        run = self.check_new(ours)
        self.assertIn("Dependabot's message does not state every version", run.stdout)

    def test_a_rebase_with_the_same_versions_passes(self) -> None:
        self.add(7, commit(single("a", "1.0.0", "1.1.0")))
        approved = self.approve()
        # The metadata's own version field can lag behind (#181: 4.39.6 there,
        # 4.39.7 in the title, the text and the diff), so it decides nothing
        self.commits[7] = [commit(single("a", "1.0.0", "1.1.0", version="1.0.9"), sha="d" * 40)]
        run = self.script("check", approved, "7")
        self.assert_stops(run)
        self.assertIn(f"#7\thead\t{'d' * 40}", run.stdout.splitlines())

    def test_stops_when_a_version_changed_after_the_approval(self) -> None:
        self.add(7, commit(group(("a", "1.0.0", "1.1.0"), ("b", "2.0.0", "2.1.0"))))
        approved = self.approve()
        # The second change needs a line of its own: the user approves lines
        for new in ("1.2.0", "1.3.0"):
            with self.subTest(new=new):
                self.commits[7] = [commit(group(("a", "1.0.0", new), ("b", "2.0.0", "2.1.0")), sha="d" * 40)]
                self.assert_stops(
                    self.script("check", approved, "7"),
                    "changed after the approval: was a 1.0.0 -> 1.1.0, b 2.0.0 -> 2.1.0;"
                    f" now a 1.0.0 -> {new}, b 2.0.0 -> 2.1.0",
                )

    def test_refuses_a_pull_request_outside_the_approved_table(self) -> None:
        self.add(70, commit(single("a", "1.0.0", "1.1.0")))
        approved = self.approve()
        self.add(7, commit(single("a", "1.0.0", "1.1.0")))
        run = self.script("check", approved, "7")
        self.assertEqual((run.returncode, run.stdout), (2, ""), run.stderr)
        self.assertIn("#7 is not in the approved table", run.stderr)

    def test_a_failed_read_is_never_a_pass(self) -> None:
        self.add(7, commit(single("a", "1.0.0", "1.1.0")))
        approved = self.approve()
        for name, broken, table in (("api", {"/pulls/7/commits"}, approved), ("table", set(), approved + ".missing")):
            with self.subTest(read=name):
                self.broken = broken
                run = self.script("check", table, "7")
                self.assertEqual((run.returncode, run.stdout), (2, ""), run.stderr)
                self.assertIn("could not read", run.stderr)

    def test_wrong_arguments_are_refused(self) -> None:
        for args in ((), ("list",), ("list", "trunk"), ("check", "x"), ("merge", "x", "7")):
            with self.subTest(args=args):
                run = self.script(*args)
                self.assertEqual((run.returncode, run.stdout), (2, ""), run.stderr)
                self.assertIn("usage:", run.stderr)


if __name__ == "__main__":
    unittest.main()
