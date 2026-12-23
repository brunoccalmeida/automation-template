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
# --log-opts=HEAD: without it gitleaks runs `git log --all`, and with a full
# checkout a secret on any other branch would fail every pull request.
# --redact does not cover the debug lines, which print the text gitleaks
# decodes (base64, percent, unicode), secrets included: only "command
# aborted" is kept of them.

[ $# -eq 1 ] || { echo "usage: scan-secrets.sh <gitleaks>" >&2; exit 2; }

# The findings (stdout) go straight to the output; the log (stderr) is kept.
# A log line is "<time> <level> <message>"
exec 3>&1
log=$("$1" git --log-opts=HEAD --redact --verbose --log-level=debug . 2>&1 >&3)
status=$?
log=$(printf '%s\n' "$log" | sed '/^[^ ]* DBG /{/^[^ ]* DBG command aborted /!d;}')
printf '%s\n' "$log" >&2

case $log in
  *"stderr is not empty"* | *"command aborted"*)
    echo "scan-secrets: the scan is not complete: git reported an error or a warning while gitleaks read the history (see the [git] and \"command aborted\" lines above), so a secret may be unseen" >&2
    [ "$status" -ne 0 ] || status=1
    ;;
esac

exit "$status"
