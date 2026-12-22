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
# #202: the longest wait with no Dependabot job in sight, a retried command
# included; a visible job is waited for up to Monitor's cap
NO_JOB_CAP_SECONDS = 300
JOB_URL = "https://github.com/o/r/actions/runs/1"
FENCE = re.compile(r"^[ \t]*```sh\n(.*?)^[ \t]*```", re.DOTALL | re.MULTILINE)
PRELUDE = """\
sleep() { echo slept >&2; SECONDS=$((SECONDS + ${FAKE_SLEEP_STEP:-1000})); }
gh() {
  case "$*" in
    *state,headRefOid*) [ "$SECONDS" -lt "${FAKE_PR_FAILS_FROM:-9999}" ] || return 1; echo "$FAKE_PR" ;;
    *actions/runs*'and .status != "completed")'*)
      [ -z "$FAKE_JOB_FAILS" ] || return 1
      if [ "$SECONDS" -ge "${FAKE_JOB_ENDS:-99999}" ]; then echo none; else echo "${FAKE_JOB:-none}"; fi ;;
    *actions/runs*)
      if [ "$SECONDS" -ge "${FAKE_JOB_ENDS:-99999}" ]; then echo "completed ${FAKE_JOB#* }"; else echo "${FAKE_JOB:-none}"; fi ;;
    *pulls/42/commits*) [ "$SECONDS" -lt "${FAKE_COMMITS_FAIL_FROM:-9999}" ] || return 1; echo "isort" ;;
    *comments/5\ *now*) echo "${FAKE_FIRST_AGE:-0}" ;;
    *comments/7\ *now*) echo "${FAKE_AGE:-0}" ;;
    *comments/5\ *created_at*) echo "2026-12-22T14:53:28Z" ;;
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
# Before the command: waits for a job that is already running
RUNNING_JOB_LOOP = _loop('and .status != "completed")')


def _run(loop: str, **fake: str) -> subprocess.CompletedProcess:
    script = PRELUDE + (
        loop.replace("<n>", "42")
        .replace("<sha>", "abc123")
        .replace("<gate>", "ci-passed")
        .replace("<first-command-comment-id>", "5")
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
        self.assert_line(result, "final: pr=OPEN def456 ack=1 job=none reply=")

    def test_dependabot_wait_ends_when_the_pr_is_closed(self) -> None:
        # #148: Dependabot closed the PR as superseded and opened another one
        result = _run(DEPENDABOT_LOOP, pr="CLOSED abc123", reply="", ack="1")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, "final: pr=CLOSED abc123 ack=1 job=none reply=")

    def test_dependabot_timeout_names_its_case(self) -> None:
        cases = (
            ("0", "none", "command dropped"),
            ("1", "none", "acknowledged, no job found"),
            ("1", f"completed {JOB_URL}", "job finished without a new head"),
        )
        for ack, job, case in cases:
            with self.subTest(case=case):
                # The retry was just posted, so its acknowledgement window is
                # still open when the total runs out
                result = _run(DEPENDABOT_LOOP, pr="OPEN abc123", reply="", ack=ack, job=job, first_age="290")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assert_line(result, f"timeout: {case}: pr=OPEN abc123 ack={ack} job={job}")

    def test_dependabot_wait_goes_on_while_the_job_runs(self) -> None:
        # Large groups took up to 970 s (#202); a job with no thumbs-up counts
        # too, as in supabase-app-hardening#119
        for ack, status in (("1", "in_progress"), ("1", "queued"), ("0", "in_progress")):
            with self.subTest(ack=ack, status=status):
                job = f"{status} {JOB_URL}"
                result = _run(DEPENDABOT_LOOP, pr="OPEN abc123", reply="", ack=ack, job=job, sleep_step="100")
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assert_line(result, f"timeout: job still running: pr=OPEN abc123 ack={ack} job={job}")
                self.assertGreater(100 * result.stderr.splitlines().count("slept"), 970)

    def test_dependabot_wait_ends_when_the_job_finishes_without_a_new_head(self) -> None:
        # The poll after the one that first sees it finished confirms it
        job = f"in_progress {JOB_URL}"
        result = _run(DEPENDABOT_LOOP, pr="OPEN abc123", reply="", ack="1", job=job, job_ends="400", sleep_step="100")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, f"finished: pr=OPEN abc123 ack=1 job=completed {JOB_URL} reply=")
        self.assertEqual(result.stderr.splitlines().count("slept"), 5, result.stderr)

    def test_dependabot_failed_read_does_not_end_the_wait_for_a_running_job(self) -> None:
        job = f"in_progress {JOB_URL}"
        result = _run(
            DEPENDABOT_LOOP, pr="OPEN abc123", pr_fails_from="200", reply="", ack="1", job=job, sleep_step="100"
        )
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertGreater(100 * result.stderr.splitlines().count("slept"), 970)

    def test_dependabot_timeout_does_not_diagnose_a_failed_read(self) -> None:
        # From the start, and after good reads whose values are now old
        for start in ("0", "100"):
            with self.subTest(fails_from=start):
                result = _run(
                    DEPENDABOT_LOOP, pr="OPEN abc123", pr_fails_from=start, reply="", ack="1", job="none", sleep_step="20"
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn("timeout: state not known, the last read failed: ", result.stdout)

    def test_dependabot_wait_ends_early_when_the_command_is_dropped(self) -> None:
        # #139: no thumbs-up and no job; #202: known after 60 s, not 300 s
        result = _run(DEPENDABOT_LOOP, pr="OPEN abc123", reply="", ack="0", sleep_step="20")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, "dropped: pr=OPEN abc123 ack=0 job=none reply=")
        self.assertEqual(result.stderr.splitlines().count("slept"), 3, result.stderr)

    def test_dependabot_retry_gets_its_own_acknowledgement_window(self) -> None:
        result = _run(DEPENDABOT_LOOP, pr="OPEN abc123", reply="", ack="0", first_age="80", sleep_step="20")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stderr.splitlines().count("slept"), 3, result.stderr)

    def test_dependabot_total_counts_from_the_first_command(self) -> None:
        # A wait restarted 200 s after the first command has only the rest
        for first_age in (0, 200):
            with self.subTest(first_age=first_age):
                result = _run(
                    DEPENDABOT_LOOP, pr="OPEN abc123", reply="", ack="1", first_age=str(first_age), sleep_step="20"
                )
                self.assertEqual(result.returncode, 1, result.stderr)
                waited = 20 * result.stderr.splitlines().count("slept")
                self.assertGreater(waited, 0, result.stderr)
                self.assertLessEqual(first_age + waited + POLL_MARGIN_SECONDS, NO_JOB_CAP_SECONDS)

    def test_no_running_job_lets_the_command_go_at_once(self) -> None:
        result = _run(RUNNING_JOB_LOOP, job="none")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, "final: job=none waited_for=")
        self.assertNotIn("slept", result.stderr)

    def test_running_job_is_waited_for_before_any_command(self) -> None:
        result = _run(RUNNING_JOB_LOOP, job=JOB_URL, job_ends="1000", sleep_step="100")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assert_line(result, f"final: job=none waited_for={JOB_URL}")
        self.assertEqual(result.stderr.splitlines().count("slept"), 10, result.stderr)

    def test_running_job_wait_prints_its_timeout(self) -> None:
        for fake, line in (
            ({"job": JOB_URL}, f"timeout: job still running: {JOB_URL}"),
            ({"job_fails": "1"}, "timeout: state not known, the last read failed"),
            # A job seen before the reads began to fail is old news
            ({"job": JOB_URL, "commits_fail_from": "1000"}, "timeout: state not known, the last read failed"),
        ):
            with self.subTest(**fake):
                result = _run(RUNNING_JOB_LOOP, **fake)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assert_line(result, line)

    def test_dependabot_job_is_matched_the_same_way_before_and_during_the_wait(self) -> None:
        # The two loops each carry the match
        for pattern in (r"\bdeps=\$\(gh api .*?\'\)", r"select\(\(\.display_title .*? == env\.deps\)"):
            with self.subTest(pattern=pattern):
                found = [re.findall(pattern, block) for block in (RUNNING_JOB_LOOP, DEPENDABOT_LOOP)]
                self.assertEqual(len(found[0]), 1, found)
                self.assertEqual(found[0], found[1])

    def test_deadlines_end_before_their_cap(self) -> None:
        # The deadline is checked before each sleep, so the timeout line
        # comes one sleep and one poll after it
        limits = (
            ("merge", MERGE_LOOP, r"deadline=\$\(\(SECONDS \+ (\d+)", MONITOR_CAP_SECONDS),
            ("job already running", RUNNING_JOB_LOOP, r"deadline=\$\(\(SECONDS \+ (\d+)", MONITOR_CAP_SECONDS),
            ("dependabot, no job", DEPENDABOT_LOOP, r"limit=\$\(\(SECONDS \+ (\d+)", NO_JOB_CAP_SECONDS),
            ("dependabot, job running", DEPENDABOT_LOOP, r"job_limit=\$\(\(SECONDS \+ (\d+)", MONITOR_CAP_SECONDS),
        )
        for name, loop, pattern, cap in limits:
            with self.subTest(limit=name):
                limit = re.search(rf"(?<![a-z_]){pattern}", loop)
                self.assertIsNotNone(limit, f"no {name} limit in the loop")
                interval = int(re.search(r"sleep (\d+)", loop).group(1))
                self.assertLessEqual(int(limit.group(1)) + interval + POLL_MARGIN_SECONDS, cap)


if __name__ == "__main__":
    unittest.main()
