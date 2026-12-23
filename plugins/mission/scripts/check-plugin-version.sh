#!/bin/sh
# SessionStart hook (matcher "startup|clear"): warn the user and Claude when
# the installed plugin is not the published one (issues #32 and #194).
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
# marketplace repository it names, as this one is. A merge that touches only
# documentation also moves HEAD, and then an update really does install a
# new version, so the warning is accurate, not noise.
#
# The warning goes out twice, and only when the versions differ: as
# systemMessage, the "warning message shown to the user", and as
# additionalContext, added to Claude's context before the first prompt, so
# the mission proposal can say to update first (Hooks reference, JSON output
# and SessionStart decision control). When they match, nothing is printed:
# plain stdout would enter Claude's context too. The context is written as
# facts, not commands, as the Hooks reference advises ("Add context for
# Claude"). It guards visibility, not safety:
# anything unexpected prints nothing and says why on stderr. POSIX sh, grep,
# sed and git only, because the plugin runs in projects of any stack, and on
# Windows through Git Bash.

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
published=$(GIT_TERMINAL_PROMPT=0 GIT_ASKPASS='' GCM_INTERACTIVE=false git ls-remote "$repository" HEAD | tr -d '\r' |
  sed -nE 's/^([0-9a-f]{40})[[:space:]]+HEAD$/\1/p' | cut -c1-12)
if [ -z "$published" ]; then
  say "could not read HEAD of $repository; skipping"
  exit 0
fi

if [ "$installed" = "$published" ]; then
  exit 0
fi

update="claude plugin update mission@brunoccalmeida-plugins"
message="Plugin mission is outdated: installed $installed, published $published. To update, run $update in the shell. The 'Restart to apply changes' it prints at the end means: run /reload-plugins in this session or open a new session; until then, the open session keeps the old version."
context="The mission plugin loaded in this session is outdated: installed $installed, published $published. The user updates it with $update in the shell, then /reload-plugins in this session; updating before starting a mission runs the mission on the published version."
printf '{"systemMessage":"%s","hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"%s"}}\n' "$message" "$context"
