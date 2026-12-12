#!/bin/sh
# SessionStart hook (matchers "startup" and "clear"): the first step of the
# mission cycle in .claude/rules/core.md, run by Claude Code instead of
# remembered. Plain stdout enters Claude's context (Hooks reference,
# SessionStart), capped at 10,000 characters, so it carries only the live
# lists and points at the session summary, which is larger than that.
#
# A failed gh call prints its error where the list would be, so Claude sees
# the cause instead of an empty list it would read as "nothing open". POSIX
# sh and gh only: the core names no stack, and on Windows Claude Code runs
# hooks through Git Bash.

list() {
  title=$1
  shift
  if output=$(gh "$@" 2>&1); then
    printf '%s:\n%s\n\n' "$title" "${output:-none}"
  else
    printf '%s: unavailable, `gh %s` failed:\n%s\n\n' "$title" "$*" "$output"
  fi
}

# Open Dependabot alerts whose GHSA ID no open issue cites in its title or
# body (https://github.com/brunoccalmeida/automation-template/issues/141; the
# rule is this template's, not a GitHub convention). GitHub
# notifies only for new critical and high alerts, so a moderate or low one
# can stay open with nothing naming it:
# https://docs.github.com/en/code-security/dependabot/dependabot-alerts/configuring-notifications-for-dependabot-alerts
# The alerts endpoint needs the security_events scope, or public_repo for a
# public repository: https://docs.github.com/en/rest/dependabot/alerts
# The issues endpoint also returns pull requests, which carry a pull_request
# key: https://docs.github.com/en/rest/issues/issues
# With --paginate, gh 2.83.1 was seen applying --jq to each page (its manual
# does not say), so the pages' lines join.
untracked_alerts() {
  title="Open Dependabot alerts no open issue cites by GHSA ID"
  shown_max=20
  alerts_path='repos/{owner}/{repo}/dependabot/alerts?state=open&per_page=100'
  issues_path='repos/{owner}/{repo}/issues?state=open&per_page=100'
  # Each alert line: the GHSA ID, a tab, then the line to show
  if ! alerts=$(gh api --paginate "$alerts_path" --jq '.[] | "\(.security_advisory.ghsa_id)\talert \(.number) \(.security_advisory.severity) \(.dependency.package.name) (\(.dependency.scope // "unknown scope")) \(.security_advisory.ghsa_id) \(.html_url)"' 2>&1); then
    printf '%s: unavailable, `gh api %s` failed:\n%s\n\n' "$title" "$alerts_path" "$alerts"
    return
  fi
  if ! issues=$(gh api --paginate "$issues_path" --jq '.[] | select(.pull_request == null) | .title, (.body // "")' 2>&1); then
    printf '%s: unavailable, `gh api %s` failed:\n%s\n\n' "$title" "$issues_path" "$issues"
    return
  fi
  tab=$(printf '\t')
  total=0
  shown=""
  while IFS= read -r alert; do
    [ -n "$alert" ] || continue
    case $issues in
      *"${alert%%"$tab"*}"*) continue ;;
    esac
    total=$((total + 1))
    if [ "$total" -le "$shown_max" ]; then
      shown="$shown${alert#*"$tab"}
"
    fi
  done <<ALERTS
$alerts
ALERTS
  if [ "$total" -eq 0 ]; then
    printf '%s: none\n\n' "$title"
  elif [ "$total" -gt "$shown_max" ]; then
    printf '%s, %s in all, the first %s shown:\n%s\n' "$title" "$total" "$shown_max" "$shown"
  else
    printf '%s:\n%s\n' "$title" "$shown"
  fi
}

printf 'Mission start (core.md, "Mission cycle"): read the session-summary file named in the contracts table of CLAUDE.md, then propose the highest-priority mission from the lists below and confirm it with the user.\n\n'
list "Open issues" issue list --state open
list "Open pull requests" pr list --state open
untracked_alerts
