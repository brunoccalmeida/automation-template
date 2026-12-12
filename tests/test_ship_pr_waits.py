"""Tests for the two wait loops of the mission plugin's ship-pr skill (#117).

A backgrounded wait once ended with exit code 0 after one poll and no
output, while the PR was still waiting on CI. The skill now counts a wait
as finished only on a printed result line, so every way the loop ends on
its own (a final state, a stalled auto-merge or its deadline) must print
one on stdout: under the Monitor tool only stdout lines become
notifications. The ``timeout``
line, printed one sleep and one poll after the loop's own deadline, must
also come before Monitor's 30-minute cap, or the monitor kills the loop
first and the line is never printed.

The loops are taken from SKILL.md as written and run with ``gh`` and
``sleep`` replaced by shell functions: ``gh`` answers from environment
variables, ``sleep`` advances ``SECONDS`` so a deadline passes at once.

Run: python3 -m unittest discover -s tests -v
"""

import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent / "plugins" / "mission" / "skills" / "ship-pr" / "SKILL.md"
# The loops use SECONDS, a bash variable, as the skill's "(Bash)" says
BASH = shutil.which("bash")
TIMEOUT_SECONDS = 30
MONITOR_CAP_SECONDS = 1800
# Room for the poll's gh calls after the last sleep (an estimate)
POLL_MARGIN_SECONDS = 20
FENCE = re.compile(r"^[ \t]*```sh\n(.*?)^[ \t]*```", re.DOTALL | re.MULTILINE)
PRELUDE = """\
sleep() { echo slept >&2; SECONDS=$((SECONDS + ${FAKE_SLEEP_STEP:-1000})); }
gh() {
  case "$*" in
    *state,headRefOid*) echo "$FAKE_PR" ;;
    *reactions*) echo "$FAKE_ACK" ;;
    *comments*) printf '%s' "$FAKE_REPLY" ;;
    *check-runs*) echo "$FAKE_RESULT" ;;
    *state,autoMergeRequest,mergeStateStatus*) echo "$FAKE_STATE" ;;
    *) echo "unexpected gh call: $*" >&2; return 1 ;;
  esac
}
"""


def setUpModule() -> None:
    """Fail, never skip, when ``bash`` is missing (see the ``test`` contract)."""
    if BASH is None:
        raise RuntimeError("not found on PATH: bash; the loops use its SECONDS")


def _loop(marker: str) -> str:
    blocks = [block for block in FENCE.findall(SKILL.read_text(encoding="utf-8")) if marker in block]
    if len(blocks) != 1:
        raise AssertionError(f"expected one sh block with {marker!r} in {SKILL}, found {len(blocks)}")
    return blocks[0]


MERGE_LOOP = _loop("check-runs")
DEPENDABOT_LOOP = _loop("dependabot[bot]")


def _run(loop: str, **fake: str) -> subprocess.CompletedProcess:
    script = PRELUDE + (
        loop.replace("<n>", "42")
        .replace("<sha>", "abc123")
        .replace("<gate>", "ci-passed")
        .replace("<command-comment-id>", "7")
    )
    env = {**os.environ, **{f"FAKE_{key.upper()}": value for key, value in fake.items()}}
    return subprocess.run(
        [BASH, "-c", script],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=TIMEOUT_SECONDS,
    )


class WaitLoopTest(unittest.TestCase):
    def assert_line(self, result: subprocess.CompletedProcess, expected: str) -> None:
        self.assertIn(expected, result.stdout.splitlines(), f"stdout={result.stdout!r} stderr={result.stderr!r}")

    def test_merge_wait_prints_its_final_line_on_stdout(self) -> None:
        result = _run(MERGE_LOOP, state="MERGED true CLEAN", result="success")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, "final: MERGED true CLEAN ci-passed=success")

    def test_merge_wait_prints_its_timeout_on_stdout(self) -> None:
        result = _run(MERGE_LOOP, state="OPEN true BLOCKED", result="pending")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assert_line(result, "timeout: OPEN true BLOCKED ci-passed=pending")

    def test_merge_wait_ends_when_auto_merge_stalls(self) -> None:
        # #140: the gate is green and the PR CLEAN, yet auto-merge never fires
        # Before the grace period passes this is normal: each 100 s sleep
        # stays in it until the third one reaches 300 s
        result = _run(MERGE_LOOP, state="OPEN true CLEAN", result="success", sleep_step="100")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, "stalled: OPEN true CLEAN ci-passed=success")
        self.assertEqual(result.stderr.splitlines().count("slept"), 3, result.stderr)

    def test_merge_wait_does_not_stall_while_the_pr_is_not_clean(self) -> None:
        # A green gate with another requirement pending (BLOCKED) is still a wait
        result = _run(MERGE_LOOP, state="OPEN true BLOCKED", result="success")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assert_line(result, "timeout: OPEN true BLOCKED ci-passed=success")

    def test_dependabot_wait_prints_its_final_line_on_stdout(self) -> None:
        result = _run(DEPENDABOT_LOOP, pr="OPEN def456", reply="", ack="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, "final: pr=OPEN def456 ack=1 reply=")

    def test_dependabot_wait_prints_its_timeout_on_stdout(self) -> None:
        # Acknowledged, but the head, the state and the comments never change
        result = _run(DEPENDABOT_LOOP, pr="OPEN abc123", reply="", ack="1")
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assert_line(result, "timeout: pr=OPEN abc123 ack=1")

    def test_dependabot_wait_ends_when_the_pr_is_closed(self) -> None:
        # #148: Dependabot closed the PR as superseded and opened another one
        result = _run(DEPENDABOT_LOOP, pr="CLOSED abc123", reply="", ack="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, "final: pr=CLOSED abc123 ack=1 reply=")

    def test_dependabot_wait_ends_when_the_command_is_not_acknowledged(self) -> None:
        # #139: no thumbs-up from Dependabot once the acknowledgement window passed
        # Before it, no reaction yet is normal: each 100 s sleep stays in the
        # window until the third one reaches 300 s
        result = _run(DEPENDABOT_LOOP, pr="OPEN abc123", reply="", ack="0", sleep_step="100")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, "final: pr=OPEN abc123 ack=0 reply=")
        self.assertEqual(result.stderr.splitlines().count("slept"), 3, result.stderr)

    def test_deadlines_end_before_the_monitor_cap(self) -> None:
        # The deadline is checked before each sleep, so the timeout line
        # comes one sleep and one poll after it
        for name, loop in (("merge", MERGE_LOOP), ("dependabot", DEPENDABOT_LOOP)):
            with self.subTest(loop=name):
                deadline = int(re.search(r"SECONDS \+ (\d+)", loop).group(1))
                interval = int(re.search(r"sleep (\d+)", loop).group(1))
                self.assertLessEqual(deadline + interval + POLL_MARGIN_SECONDS, MONITOR_CAP_SECONDS)


if __name__ == "__main__":
    unittest.main()
