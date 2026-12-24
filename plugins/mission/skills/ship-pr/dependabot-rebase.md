# Bring a Dependabot PR up to date

For a PR opened by Dependabot whose `BEHIND` or `DIRTY` was confirmed by a second read. `ship-pr` (step 2) and `ship-dependabot` both follow this file, so the procedure exists once ([#209](https://github.com/brunoccalmeida/automation-template/issues/209)). "Step N" and "the "Any other PR" item" are those of `ship-pr`'s [`SKILL.md`](SKILL.md); "item N" is one of the list below. `<gate>` and `main-branch` are contracts, as there.

First read the `gate` on its head: `gh api "repos/{owner}/{repo}/commits/<sha>/check-runs?check_name=<gate>" --jq '[.check_runs[] | select(.status == "completed")][0].conclusion // "pending"'`. If it failed, diagnose from the log (`gh run view <run-id> --log-failed`). When the fix is a commit on the branch that Dependabot cannot make (for example a human approval the project's rules require for the new version), a rebase only delays the PR, so skip the request and take the "Any other PR" item: merge the `main-branch` into the branch, commit the fix, have it reviewed ([`review-commit.md`](review-commit.md)) and only then plain push. A fix the project's rules reserve for a human (an approval of a reviewed version): show the user what you reviewed and commit it only with their agreement. Why: "Dependabot will stop rebasing a pull request once extra commits have been pushed to it" (page below), so after that commit the branch stays yours to update ([#145](https://github.com/brunoccalmeida/automation-template/issues/145)). If the branch already has a commit that is not Dependabot's (`gh api "repos/{owner}/{repo}/pulls/<n>/commits?per_page=100" --jq '[.[] | select(.author.login != "dependabot[bot]")] | length'` is not 0), it is yours to update: take the "Any other PR" item too. Otherwise ask Dependabot to rebase it, and update its branch yourself only in item 4. Why: "Dependabot will stop rebasing a pull request once extra commits have been pushed to it" ([managing pull requests for dependency updates](https://docs.github.com/en/code-security/dependabot/working-with-dependabot/managing-pull-requests-for-dependency-updates)), while "by default, Dependabot automatically rebases pull requests to resolve any conflicts" (same page), so its own rebase is the fix. It checks a PR "in conflict after a recent push to the target branch" ([`rebase-strategy`](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference)), so the state read may already be on its way out; the comment is harmless then (observed: it answers that the PR is already up to date).

1. Note the title (`gh pr view <n> --json title --jq .title`; Dependabot's names the version). Then wait, in the background as in step 4, for a Dependabot job already running for this PR (a merge may have started it, or an earlier run of this skill timed out on it); with none it ends at once:

   ```sh
   n=<n>; : "${n:?}"; deadline=$((SECONDS + 1750)); waited=
   until job=; deps=$(gh api "repos/{owner}/{repo}/pulls/$n/commits?per_page=100" --jq '[.[].commit.message | scan("(?m)^- dependency-name: \"?([^\"\\r\\n]+)") | .[0]] | unique | join(", ")') && export deps \
     && job=$(gh api "repos/{owner}/{repo}/actions/runs?event=dynamic&per_page=100" --jq '[.workflow_runs[] | select(.path == "dynamic/dependabot/dependabot-updates" and .status != "completed") | select((.display_title | capture(" for (?<d>.+) - Update #").d | split(", ") | unique | join(", ")) == env.deps) | .html_url][0] // "none"') \
     && [ "$job" = none ]
   do waited=${job:-$waited}
      [ "$SECONDS" -lt "$deadline" ] || {
        if [ -n "$job" ]; then echo "timeout: job still running: $job"; else echo "timeout: state not known, the last read failed"; fi
        exit 1; }; sleep 20; done
   echo "final: job=$job waited_for=$waited"
   ```

   `waited_for=` with a link: the job may have changed the PR, so go back to the start of step 2, and compare the title as in item 3. `timeout:`: stop and report it, posting no command. `waited_for=` empty: no job, go on. Post the command and keep its id: `id=$(gh api "repos/{owner}/{repo}/issues/<n>/comments" -f body='@dependabot rebase' --jq .id) && echo "$id"` (the [issue comments API](https://docs.github.com/en/rest/issues/comments) also takes pull requests, and `-f` makes `gh api` send a `POST`). A non-zero exit or an empty id: stop and report it. If the comment is blocked (a permission prompt denied, the auto mode classifier), ask the user to post it and give you its id (the number after `#issuecomment-` in its link); never fall back to updating the branch.
2. Wait in the background, as in step 4. `first` stays the id of the first command and `id` is the latest one (the same id until a retry). The wait ends when the PR is no longer open on the same head, when Dependabot answers with a comment, when the command was dropped (60 s with no :+1: from Dependabot on it, [reactions API](https://docs.github.com/en/rest/reactions/reactions), and no job for this PR), when the job finished and changed nothing, or at a limit: 5 minutes from the first command, a retry included, while no job is in sight; 1750 s, as in step 4, once a job is queued or running:

   ```sh
   n=<n>; sha=<sha>; first=<first-command-comment-id>; id=<command-comment-id>; : "${n:?}" "${sha:?}" "${first:?}" "${id:?}"
   age() { gh api "repos/{owner}/{repo}/issues/comments/$1" --jq '[now - (.created_at | fromdateiso8601), 0] | max | floor'; }
   total=$(age "$first") && since=$(age "$id") \
     && posted=$(gh api "repos/{owner}/{repo}/issues/comments/$first" --jq .created_at) \
     && deps=$(gh api "repos/{owner}/{repo}/pulls/$n/commits?per_page=100" --jq '[.[].commit.message | scan("(?m)^- dependency-name: \"?([^\"\\r\\n]+)") | .[0]] | unique | join(", ")') \
     || { echo "not started: could not read the command or the PR"; exit 1; }
   export posted deps; limit=$((SECONDS + 260 - total)); job_limit=$((SECONDS + 1750)); ack_by=$((SECONDS + 60 - since)); label=final; seen=
   until known=; job=$(gh api "repos/{owner}/{repo}/actions/runs?event=dynamic&per_page=100" --jq '[.workflow_runs[] | select(.path == "dynamic/dependabot/dependabot-updates" and (.status != "completed" or .created_at >= env.posted)) | select((.display_title | capture(" for (?<d>.+) - Update #").d | split(", ") | unique | join(", ")) == env.deps) | .status + " " + .html_url][0] // "none"') \
     && ack=$(gh api "repos/{owner}/{repo}/issues/comments/$id/reactions?per_page=100" --jq '[.[] | select(.content == "+1" and .user.login == "dependabot[bot]")] | length') \
     && pr=$(gh pr view "$n" --json state,headRefOid --jq '.state + " " + .headRefOid') \
     && reply=$(gh api --paginate "repos/{owner}/{repo}/issues/$n/comments?per_page=100" --jq ".[] | select(.user.login == \"dependabot[bot]\" and .id > $first) | .body | split(\"\n\")[0]") \
     && known=1 \
     && { case "$job" in none | "completed "*) ;; *) limit=$job_limit ;; esac
          [ "$pr" != "OPEN $sha" ] || [ -n "$reply" ] \
            || { [ "$ack $job" = "0 none" ] && [ "$SECONDS" -ge "$ack_by" ] && label=dropped; } \
            || { [ "${job%% *}" = completed ] && [ "$job" = "$seen" ] && label=finished; } \
            || { seen=$job; false; }; }
   do [ "$SECONDS" -lt "$limit" ] || {
        case "$known $ack $job" in
          "1 0 none") why="command dropped" ;;
          "1 "*" none") why="acknowledged, no job found" ;;
          "1 "*" completed "*) why="job finished without a new head" ;;
          "1 "*) why="job still running" ;;
          *) why="state not known, the last read failed" ;;
        esac
        echo "timeout: $why: pr=$pr ack=$ack job=$job"; exit 1; }; sleep 20; done
   echo "$label: pr=$pr ack=$ack job=$job reply=$reply"
   ```

   Why two limits: with no job there is nothing to wait for, while one short limit for both would cut healthy rebases ("Short deadlines can cause some more expensive requests to fail consistently", [SRE book](https://sre.google/sre-book/addressing-cascading-failures/)). Dependabot recomputes a group one dependency at a time ([`group_update_creation.rb`](https://github.com/dependabot/dependabot-core/blob/main/updater/lib/dependabot/updater/group_update_creation.rb)). Measured ([#202](https://github.com/brunoccalmeida/automation-template/issues/202)): an accepted command got its :+1: within 5 s; jobs of up to 9 dependencies took at most 198 s, and 8 of the 13 with 10 or more took over 300 s, up to 970 s. GitHub gives no figure for a rebase and ends a job at 55 minutes ([Dependabot errors](https://docs.github.com/en/code-security/reference/supply-chain-security/troubleshoot-dependabot/dependabot-errors)), so 1750 s is the longest the Monitor tool allows, not a proof that the job is stuck; 60 s and 5 minutes are judgment calls. The 260 s leave room for the last sleep and poll. GitHub documents no link from a job run to its PR, so the loop compares the dependencies in the run's title with the ones in Dependabot's commit message (observed format; a title GitHub cut short is not matched). The job is read before the PR, so a finished job is never paired with a head read before its push. `not started:` means a read before the loop failed (seen once: HTTP 503): start the same wait again with the same ids; the 5 minutes still count from the first command.

3. Read the result line in this order:
   - `pr=CLOSED` (Dependabot closed the PR, for example as superseded by a new one, [#148](https://github.com/brunoccalmeida/automation-template/issues/148)): stop and report its reply. Look for the replacement (`gh pr list --author app/dependabot --json number,title`) and name it: it needs its own `/mission:ship-pr <n>` run after the user reviews what it changes; never merge it in this run. `pr=MERGED`: go to step 5.
   - `dropped:`: Dependabot neither acknowledged the command, which it does with a :+1: reaction ([managing Dependabot pull requests](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/manage-your-dependency-security/manage-dependabot-prs)), nor started a job. After the first command, post it once more right away and wait again with the same `first` and the new `id`: the 5 minutes keep running ([#139](https://github.com/brunoccalmeida/automation-template/issues/139): a dropped command worked when posted again). After the second, update the branch without Dependabot, item 4.
   - `finished:`: the job ended with no new head and no reply. Stop and report its link and the reason in its log (`gh run view <run-id> --log`).
   - `timeout:`: stop and report the case the line names, with the job's link if it has one; do not touch the branch and do not start another wait. `command dropped`: the time ran out before the retry could be judged; the user can run `/mission:ship-pr <n>` again. `job still running`: the user can run it again at any time; item 1 waits for that job and posts no new command meanwhile. `job finished without a new head`: as `finished:`. `acknowledged, no job found` and `state not known`: say that the job's state could not be read; Dependabot may be working on the branch.
   - Otherwise go back to the start of step 2: the new head needs a fresh read, and step 3 pins it. If the title differs from the one noted in item 1, the rebase changed the update (a rebase that re-resolves the version is not documented either way): show the user both titles and go on to step 3 only with their agreement. If the PR is still `BEHIND` or `DIRTY` on the same head after Dependabot answered: stop and report its answer (what it says for a PR it will not rebase is not documented). `@dependabot recreate` overwrites any edits on the branch, so it is the user's call.

4. Only after two dropped commands: run the wait of item 1 again and read `gh pr view <n> --json state,headRefOid,mergeStateStatus`. A `waited_for=` link or a head other than `<sha>`: Dependabot is working after all, go back to the start of step 2. A `timeout:`: stop and report. No job on the same head:
   - `BEHIND`: `gh pr update-branch <n>`, alone in the command, tell the user that Dependabot ignored both commands and that the branch is now ours to update, and read the head every 10 s until it is no longer `<sha>`, for at most 2 min (if it persists, stop and report); only then go back to the start of step 2, which on the old head would ask Dependabot again. It adds a merge commit of the `main-branch`, so Dependabot stops rebasing this PR (quoted above); that costs little when the PR merges next, and `@dependabot recreate` hands it back, overwriting the commit. Done by hand in four PRs whose commands were ignored, all merged within 17 minutes ([#202](https://github.com/brunoccalmeida/automation-template/issues/202)).
   - `DIRTY`: stop and ask the user. The conflict is usually in a lockfile, which has to be regenerated, not merged by hand.
   - Any other state: go back to the start of step 2.

Merging one Dependabot PR usually leaves the other open ones `BEHIND` or `DIRTY`; each one takes this file when its turn comes.
