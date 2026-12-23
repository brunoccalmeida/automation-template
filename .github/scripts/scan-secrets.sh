#!/bin/sh
# Scan the history of HEAD for secrets with gitleaks, and fail when it was
# not read in full
# (https://github.com/brunoccalmeida/automation-template/issues/221). Run
# from the repository root, with the path of the gitleaks binary:
#   sh .github/scripts/scan-secrets.sh <gitleaks>
# Exit 1: a secret, or a scan that is not complete; the message says which.
#
# gitleaks 8.30.1 exits 0 with "no leaks found" when git fails under it
# (https://github.com/gitleaks/gitleaks/issues/1981,
# https://github.com/gitleaks/gitleaks/issues/2129). Its log has two signs:
#   - "stderr is not empty": git wrote a line gitleaks does not know, and
#     gitleaks stopped reading there, even if git went on and succeeded. A
#     harmless warning fails too, because what came after it may be unread;
#   - "command aborted", a debug line: git ended with an error, with or
#     without a message.
# The number of commits scanned is no sign: it is above 0 when git fails
# halfway, and 0 for a history of empty commits.
# Known gap: gitleaks also stops, with no sign at all, at a diff its parser
# rejects; seen only with a diff malformed by hand.
# These lines are not a documented interface: a new gitleaks version may
# change them, so test the script with it before bumping the pin.
#
# HEAD in --log-opts: without it gitleaks runs `git log --all`, and with a full
# checkout a secret on any other branch would fail every pull request.
#
# By default `git log -p` shows no diff for a merge commit, so a secret typed
# while resolving a conflict would go unseen
# (https://github.com/brunoccalmeida/automation-template/issues/223). Two scans:
#   - remerge: git redoes each merge and shows only what the commit changed on
#     top of it, so a finding of a merged branch is not reported again under
#     the merge commit, where its .gitleaksignore fingerprint does not match;
#   - first-parent, for merges of three or more parents only, which git skips
#     in the remerge format. Here a finding of a merged branch is repeated.
# --redact does not cover the debug lines, which print the text gitleaks
# decodes (base64, percent, unicode), secrets included: only "command
# aborted" is kept of them.

[ $# -eq 1 ] || { echo "usage: scan-secrets.sh <gitleaks>" >&2; exit 2; }

# The findings (stdout) go straight to the output; the log (stderr) is kept.
# A log line is "<time> <level> <message>"
exec 3>&1
status=0
incomplete=
for log_opts in "--diff-merges=remerge HEAD" "--min-parents=3 --diff-merges=first-parent HEAD"; do
  log=$("$1" git --log-opts="$log_opts" --redact --verbose --log-level=debug . 2>&1 >&3)
  scan_status=$?
  [ "$status" -ne 0 ] || status=$scan_status
  log=$(printf '%s\n' "$log" | sed '/^[^ ]* DBG /{/^[^ ]* DBG command aborted /!d;}')
  printf '%s\n' "$log" >&2

  case $log in
    *"stderr is not empty"* | *"command aborted"*) incomplete=1 ;;
  esac
done

if [ -n "$incomplete" ]; then
  echo "scan-secrets: the scan is not complete: git reported an error or a warning while gitleaks read the history (see the [git] and \"command aborted\" lines above), so a secret may be unseen" >&2
  [ "$status" -ne 0 ] || status=1
fi

exit "$status"
