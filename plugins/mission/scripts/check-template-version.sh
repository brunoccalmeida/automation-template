#!/bin/sh
# SessionStart hook (matcher "startup|clear"): warn the user and Claude when
# a project generated with Copier is behind the latest release of its template
# (issue #195). It lives in the plugin, not in the template, because a warning
# that a copier update is due must not need that update to arrive (ADR 0024).
#
# Current version: _commit in .copier-answers.yml, the tag the project was
# rendered from. A project rendered from an untagged commit has git describe's
# output there (v1.0.0-3-g1998ccc), which names no release: skipped.
#
# Latest version: the highest vX.Y.Z tag of _src_path, read with git
# ls-remote, as Copier itself lists them (Copier 9.19.1 source, _vcs.py,
# get_latest_tag). Pre-releases do not count: copier update skips them too.
# "copier check-update" answers the same question, but it clones the template
# (6 to 7 s against 0.5 s, measured on Windows) and needs Copier installed,
# and the first prompt waits for this hook.
#
# Output and failures follow check-plugin-version.sh: systemMessage for the
# user and additionalContext for Claude, only when behind; anything unexpected
# prints nothing and says why on stderr. POSIX sh, tr, sed, grep, awk and git.

say() {
  printf 'check-template-version: %s\n' "$*" >&2
}

answers="${CLAUDE_PROJECT_DIR:-.}/.copier-answers.yml"
if [ ! -f "$answers" ]; then
  say "no .copier-answers.yml in the project; skipping"
  exit 0
fi

# A top-level scalar of the answers file, without its YAML quotes
answer() {
  tr -d '\r' <"$answers" | sed -nE "s/^$1:[[:space:]]*(.*)\$/\\1/p" |
    sed -E -e "s/^'(.*)'\$/\\1/" -e 's/^"(.*)"$/\1/'
}

current=$(answer _commit)
if ! printf '%s\n' "$current" | grep -qxE 'v[0-9]+\.[0-9]+\.[0-9]+'; then
  say "_commit is not a release tag: '$current'; skipping"
  exit 0
fi

source=$(answer _src_path)
if [ -z "$source" ]; then
  say "no _src_path in .copier-answers.yml; skipping"
  exit 0
fi

# Copier stores the source as typed. Its gh: shortcut means GitHub over HTTPS,
# and only a GitHub source has a known releases page to link.
case $source in
  gh:*) source="https://github.com/${source#gh:}" ;;
esac
notes=""
if printf '%s\n' "$source" | grep -qxE 'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+'; then
  source=${source%.git}
  notes=" Release notes: $source/releases"
  source="$source.git"
fi

if ! command -v git >/dev/null 2>&1; then
  say "git not found; skipping"
  exit 0
fi

# GIT_TERMINAL_PROMPT=0: a repository that asks for credentials fails at once
# instead of waiting for input nobody can type. git's own error goes to stderr.
if ! tags=$(GIT_TERMINAL_PROMPT=0 git ls-remote --tags --refs -- "$source"); then
  say "could not read the tags of $source; skipping"
  exit 0
fi

# The highest of the current version and every release tag, compared number by
# number. It is the current one when the project is up to date or ahead.
latest=$(
  {
    printf '%s\n' "$current"
    printf '%s\n' "$tags" | tr -d '\r' |
      sed -nE 's/^[0-9a-f]+[[:space:]]+refs\/tags\/(v[0-9]+\.[0-9]+\.[0-9]+)$/\1/p'
  } | awk -F '[v.]' '
    NR == 1 || $2 + 0 > a || ($2 + 0 == a && ($3 + 0 > b || ($3 + 0 == b && $4 + 0 > c))) {
      a = $2 + 0; b = $3 + 0; c = $4 + 0; tag = $0
    }
    END { print tag }'
)
if [ "$latest" = "$current" ]; then
  exit 0
fi

message="This project is behind its template: generated from $current, latest release $latest. To update, run copier update in the project root, with a clean working tree.$notes"
context="This project is behind the Copier template it was generated from: it is on $current, and the latest release is $latest. The user updates it with copier update in the project root, with a clean working tree; the update is a change of its own, reviewed in its own pull request, so it can be proposed as a mission.$notes"
printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$message" "$context"
