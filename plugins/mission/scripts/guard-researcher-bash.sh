#!/bin/sh
# PreToolUse hook on Bash: mission:researcher may run one command only,
#   sh "<plugin root>/scripts/fetch-source.sh" '<http or https URL>'
# which downloads a source and prints its text (issue #183). Every other
# Bash call of the researcher is denied; calls from anyone else are left to
# the normal permission flow, silently.
#
# A plugin subagent cannot carry hooks of its own (Subagents reference), so
# this hook fires for every Bash call of the session and tells the
# researcher apart by agent_type, which Claude Code sets to the
# plugin-scoped name inside a plugin subagent (Hooks reference, "Common input
# fields"). The decision is made here, in code, not by the model (OWASP
# LLM06:2025, "Complete mediation").
#
# The command is checked in its JSON-escaped form, as it arrives: a command
# with any backslash besides the two escaped quotes around the path (an
# escaped newline, a quote inside the URL) cannot match, so nothing can hide
# in an escape. The URL allows only characters that stay literal inside
# single quotes in sh. POSIX sh, grep, sed and tr only, like the plugin's
# other hooks.

input=$(tr -d '\r\n')

json_string() {
  # The value of the top-level key $1, still JSON-escaped. Inside a JSON
  # string the quotes around a quoted key are escaped, so the pattern only
  # matches a real key.
  printf '%s' "$input" | sed -nE "s/.*\"$1\"[[:space:]]*:[[:space:]]*\"(([^\"\\\\]|\\\\.)*)\".*/\\1/p"
}

[ "$(json_string agent_type)" = "mission:researcher" ] || exit 0

root=$(printf '%s' "$CLAUDE_PLUGIN_ROOT" | tr '\\' '/')
script="$root/scripts/fetch-source.sh"

deny() {
  printf '{"hookSpecificOutput":{"hookEventName":"PreToolUse","permissionDecision":"deny","permissionDecisionReason":"mission:researcher may run one Bash command only: sh \\"%s\\" '"'"'<url>'"'"', with one http or https URL in single quotes (percent-encode a quote or a space in it). Read local files with Read. %s"}}\n' "$script" "$1"
  exit 0
}

command=$(json_string command)
# The escaped form of: sh "<script>" '
prefix="sh \\\"$script\\\" '"
rest=${command#"$prefix"}
[ "$rest" != "$command" ] || deny "The command is not that form."

printf '%s' "$rest" | grep -Eq "^https?://[A-Za-z0-9._~:/?#@!\$&()*+,;=%-]+'\$" ||
  deny "The URL is not one plain http or https URL in single quotes."

exit 0
