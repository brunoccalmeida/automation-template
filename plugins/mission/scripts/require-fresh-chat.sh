#!/bin/sh
# UserPromptExpansion hook for /mission:ship-pr and /mission:ship-dependabot:
# block them unless they are the first message of a fresh chat (after /clear),
# so the merge phase does not re-send the context of the chat that implemented
# the mission on every tool call (issue #30).
#
# A chat has prior conversation when its transcript holds an assistant
# record. The transcript may lag the current turn (Hooks reference, common
# input fields), but earlier turns are already written, and those are the
# ones that matter here.
#
# It guards cost, not safety: anything unexpected allows the command and
# says why on stderr. POSIX sh, grep and sed only, because the plugin runs in
# projects of any stack, and on Windows through Git Bash.

say() {
  printf 'require-fresh-chat: %s\n' "$*" >&2
}

input=$(cat)

# transcript_path from the hook input, JSON-unescaped. No jq: it is not on
# every machine. The pattern matches the real key only: inside a JSON string
# the quotes around a quoted key are escaped.
transcript=$(printf '%s' "$input" | tr -d '\r\n' |
  sed -nE 's/.*"transcript_path"[[:space:]]*:[[:space:]]*"(([^"\\]|\\.)*)".*/\1/p' |
  sed -e 's/\\"/"/g' -e 's/\\\//\//g' -e 's/\\\\/\\/g')

# The typed command, for the message; the matcher lets only these two through
command=$(printf '%s' "$input" | tr -d '\r\n' |
  sed -nE 's/.*"command_name"[[:space:]]*:[[:space:]]*"(mission:ship-[a-z]+)".*/\1/p')
case $command in
  mission:ship-dependabot) again="/$command" kept="GitHub holds the pull requests, and the command lists them again" ;;
  *) again="/mission:ship-pr <n>" kept="the PR and the session summary hold everything the skill needs" ;;
esac

if [ -z "$transcript" ]; then
  say "no transcript_path in the hook input; allowing"
  exit 0
fi
if [ ! -f "$transcript" ] || [ ! -r "$transcript" ]; then
  say "transcript not readable as a file: $transcript; allowing"
  exit 0
fi

# Compact JSON, as Claude Code writes it. Quoted text inside a message is
# escaped (\"type\":\"assistant\"), so it never matches.
grep -q '"type":"assistant"' "$transcript"
case $? in
  0) ;;
  1) exit 0 ;;
  *)
    say "could not read the transcript: $transcript; allowing"
    exit 0
    ;;
esac

printf '{"decision":"block","reason":"%s only runs as the first message of a fresh chat: this chat already has a conversation, and every tool call while waiting for the merge would resend all of that context. Run /clear and then %s again; %s."}\n' "${again%% *}" "$again" "$kept"
