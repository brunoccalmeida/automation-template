#!/bin/sh
# SessionStart hook (matcher "startup|clear"): warn the user and Claude when
# the installed plugin is not the published one (issues #32, #194 and #247).
# Updates stay manual (autoUpdate: false); this makes the drift visible. It
# runs on /clear too because the published version moves with each merge
# while a session stays open, and /clear is how such a session starts its
# next mission.
#
# Installed version: a cached marketplace install lives in a directory named
# after its version, and with no "version" in the manifest that is the
# commit SHA of the marketplace, shortened to 12 characters (Plugin loading
# reference, "How Claude Code computes the version"). ${CLAUDE_PLUGIN_ROOT}
# points at that directory.
#
# Published version: HEAD of the repository named by "repository" in the
# manifest, read with git ls-remote. It assumes the plugin is hosted in the
# marketplace repository it names, as this one is.
#
# Every merge moves HEAD, also one that leaves the plugin alone, and an update
# then installs a new version with the same files. So when the versions differ,
# the plugin's directory is compared in both commits, and equal means silent.
# When that cannot be compared, the warning goes out: a needless one costs
# less than a missed one.
#
# The warning goes out twice, and only when the plugin differs: as
# systemMessage, the "warning message shown to the user", and as
# additionalContext, added to Claude's context before the first prompt, so
# the mission proposal can say to update first (Hooks reference, JSON output
# and SessionStart decision control). When it is the same, nothing is printed:
# plain stdout would enter Claude's context too. The context is written as
# facts, not commands, as the Hooks reference advises ("Add context for
# Claude"). It guards visibility, not safety: when the published version
# cannot be read, it prints nothing and says why on stderr. POSIX sh, grep,
# sed, mktemp and git only, because the plugin runs in projects of any stack,
# and on Windows through Git Bash.

say() {
  printf 'check-plugin-version: %s\n' "$*" >&2
}

root=${CLAUDE_PLUGIN_ROOT:-}
if [ -z "$root" ]; then
  say "CLAUDE_PLUGIN_ROOT is not set; skipping"
  exit 0
fi

installed=$(basename "$root")
if ! printf '%s\n' "$installed" | grep -qxE '[0-9a-f]{12}'; then
  # --plugin-dir and a relative-path plugin of a marketplace added from a local
  # path load in place, so the directory is not named after a version
  # (https://code.claude.com/docs/en/plugins/loading.md#in-place-and-copied-plugins)
  say "plugin root is not a cached install named after a commit: $root; skipping"
  exit 0
fi

# "repository" from the manifest, JSON-unescaped. No jq: it is not on every
# machine.
manifest="$root/.claude-plugin/plugin.json"
repository=$(tr -d '\r\n' <"$manifest" 2>/dev/null |
  sed -nE 's/.*"repository"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' |
  sed -e 's/\\"/"/g' -e 's/\\\//\//g' -e 's/\\\\/\\/g')
if [ -z "$repository" ]; then
  say "no repository in $manifest; skipping"
  exit 0
fi

# A repository that asks for a credential must not hold the first prompt, so
# nothing may ask the user for one. Each variable stops one way of asking:
# - GIT_TERMINAL_PROMPT=0: git "will not prompt on the terminal"
#   (https://git-scm.com/docs/git, GIT_TERMINAL_PROMPT); only that.
# - GIT_ASKPASS empty: git runs an askpass program before it tries the
#   terminal, from GIT_ASKPASS, core.askPass or SSH_ASKPASS, the first one set
#   (https://git-scm.com/docs/gitcredentials, "Requesting credentials"). Empty
#   counts as set and runs nothing (git 2.56.0 source, prompt.c, git_prompt).
# - GCM_INTERACTIVE=false: Git Credential Manager, a credential helper, shows
#   no "GUI or TTY prompts" and returns an error if it needs one
#   (https://github.com/git-ecosystem/git-credential-manager/blob/main/docs/environment.md#gcm_interactive).
# Helpers still run, so a stored credential works; a helper other than Git
# Credential Manager that asks on its own is not covered, nor is ssh (#216). git's own
# credential.interactive=false is not used: git reads it only since 2.47.
# git's error goes to stderr.
export GIT_TERMINAL_PROMPT=0 GIT_ASKPASS='' GCM_INTERACTIVE=false
published=$(git ls-remote "$repository" HEAD | tr -d '\r' |
  sed -nE 's/^([0-9a-f]{40})[[:space:]]+HEAD$/\1/p' | cut -c1-12)
if [ -z "$published" ]; then
  say "could not read HEAD of $repository; skipping"
  exit 0
fi

if [ "$installed" = "$published" ]; then
  exit 0
fi

# Succeeds only when the plugin's directory is the same git tree in both
# commits. The installed version is a short SHA, which a server does not
# resolve, so the history is fetched into a temporary repository. No --filter
# to leave the file contents out: it makes git fetch a missing object on
# demand, and with a server that ignores the filter and refuses the objects,
# git 2.39.5 started itself again without end (seen in #247). The installed
# directory itself is not compared: Claude Code adds files of its own to it
# (.in_use).
# No automatic maintenance: it could still be writing when the directory is
# removed. A slow fetch must end before the hook's 10-second timeout, which
# would drop the warning: git aborts a transfer that stays below LOW_SPEED_LIMIT
# bytes per second for LOW_SPEED_TIME seconds
# (https://git-scm.com/docs/git-config, http.lowSpeedLimit). 4 seconds cut a
# normal fetch from GitHub short (#247); 6 leave time for the ls-remote.
plugin_path=plugins/mission
same_plugin() {
  # The template is explicit because macOS mktemp ignores TMPDIR without one
  history=$(mktemp -d "${TMPDIR:-/tmp}/check-plugin-version.XXXXXX") || {
    say "could not create a temporary directory; not comparing $plugin_path"
    return 1
  }
  trap 'rm -rf "$history"' EXIT
  if ! git init --quiet --bare "$history" ||
    ! GIT_HTTP_LOW_SPEED_LIMIT=1000000 GIT_HTTP_LOW_SPEED_TIME=6 \
      git --git-dir="$history" -c gc.auto=0 -c maintenance.auto=false \
      fetch --quiet --no-tags "$repository" HEAD; then
    say "could not fetch the history of $repository; not comparing $plugin_path"
    return 1
  fi
  for commit in "$installed" "$published"; do
    if ! git --git-dir="$history" rev-parse --verify --quiet "$commit:$plugin_path" >/dev/null; then
      say "could not find $plugin_path in $commit; not comparing it"
      return 1
    fi
  done
  [ "$(git --git-dir="$history" rev-parse "$installed:$plugin_path")" = \
    "$(git --git-dir="$history" rev-parse "$published:$plugin_path")" ]
}

if same_plugin; then
  exit 0
fi

update="claude plugin update mission@brunoccalmeida-plugins"
message="Plugin mission is outdated: installed $installed, published $published. To update, run $update in the shell. The 'Restart to apply changes' it prints at the end means: run /reload-plugins in this session or open a new session; until then, the open session keeps the old version."
context="The mission plugin loaded in this session is outdated: installed $installed, published $published. The user updates it with $update in the shell, then /reload-plugins in this session; updating before starting a mission runs the mission on the published version."
printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$message" "$context"
