#!/bin/sh
# Fail if a tracked Markdown file breaks one of three rules
# (https://github.com/brunoccalmeida/automation-template/issues/113). Run from
# the repository root; exit 1 lists every problem. Arguments are Git
# pathspecs added to the listing, such as ':(exclude)template'.
#
#   - Always-loaded rule files stay under 200 lines each (core.md, "Context
#     and tokens"): CLAUDE.md or .claude/CLAUDE.md, and each .claude/rules
#     file, in subfolders too, without a paths: frontmatter. Claude Code
#     loads them all at launch (https://code.claude.com/docs/en/memory).
#   - The session summary has at most 2,000 words, because every mission reads
#     it. The number is a judgment; the summaries with no check kept growing
#     (https://github.com/brunoccalmeida/automation-template/issues/232). Only
#     the path the template renders is checked, not one the project moved.
#   - A relative link or image resolves to a file or folder of the working
#     tree. URLs, mail links and same-page anchors are not followed, and the
#     part after # is ignored. Links in code spans and fenced blocks are not
#     links (CommonMark), so they are skipped.
# A footnote definition ([^1]: text) is not a reference definition; links
# in its text are checked.
# Known gaps: a percent-encoded target (%20) is checked as written; a code
# span opened by two or more backticks is not recognised; and a file that an
# always-loaded one pulls in with @path also loads at launch and counts
# against the limit (memory docs), but imports are not followed.
#
# POSIX sh, git and awk only: the core names no stack
# (https://github.com/brunoccalmeida/automation-template/blob/main/docs/adr/0003-stack-agnostic-core-defines-contracts.md),
# and Git Bash on Windows has all of them.

LIMIT=200
WORD_LIMIT=2000

for tool in git awk; do
  command -v "$tool" > /dev/null || { echo "check-docs: $tool not found on PATH" >&2; exit 2; }
done

# core.quotePath=false prints non-ASCII paths as they are; a path Git still
# quotes is reported as not found below instead of being checked by mistake
listing=$(git -c core.quotePath=false ls-files -- '*.md' "$@") || {
  echo "check-docs: git ls-files failed; run it from the root of a git repository" >&2
  exit 2
}

status=0
report() {
  echo "$1: $2" >&2
  status=1
}

# Prints "scoped" for a file whose frontmatter declares paths:, else its
# number of lines (a last line without a newline counts)
size() {
  awk '
    { sub(/\r$/, "") }
    NR == 1 && $0 == "---" { open = 1; next }
    open && $0 == "---" { open = 0; scoped = paths }
    open && /^paths:/ { paths = 1 }
    END { print (scoped ? "scoped" : NR) }
  ' "$1"
}

words() {
  awk '{ sub(/\r$/, ""); count += NF } END { print count + 0 }' "$1"
}

# Prints the target of each inline link, image and reference definition
targets() {
  awk '
    { sub(/\r$/, "") }
    fence != "" {
      if (index($0, fence) && $0 ~ /^ ? ? ?(```|~~~)/) fence = ""
      next
    }
    /^ ? ? ?```/ { fence = "```"; next }
    /^ ? ? ?~~~/ { fence = "~~~"; next }
    /^ ? ? ?\[[^]^][^]]*\]:/ {
      line = $0
      sub(/^[^]]*\]:[ \t]*/, "", line)
      split(line, field, /[ \t]/)
      print field[1]
      next
    }
    {
      line = $0
      gsub(/`[^`]*`/, "", line)
      while (match(line, /\]\([^) \t]+/)) {
        print substr(line, RSTART + 2, RLENGTH - 2)
        line = substr(line, RSTART + RLENGTH)
      }
    }
  ' "$1"
}

# Here-documents, not pipes: the loops run in this shell, so status survives
while IFS= read -r path; do
  [ -n "$path" ] || continue
  if [ ! -f "$path" ]; then
    report "$path" "not found in the working tree (a path Git quotes, or a deleted file still staged)"
    continue
  fi

  case $path in
    CLAUDE.md | .claude/CLAUDE.md | .claude/rules/*.md)
      lines=$(size "$path")
      if [ "$lines" != scoped ] && [ "$lines" -ge "$LIMIT" ]; then
        report "$path" "$lines lines; an always-loaded rule file stays under $LIMIT (core.md, \"Context and tokens\"): move rules for one part of the code to a path-scoped rule and procedures to a skill"
      fi
      ;;
    docs/PROJECT_SESSION_SUMMARY.md)
      words=$(words "$path")
      if [ "$words" -gt "$WORD_LIMIT" ]; then
        report "$path" "$words words; the session summary has at most $WORD_LIMIT: keep the state and the next mission, and move the rest to where its first paragraph says"
      fi
      ;;
  esac

  found=$(targets "$path")
  dir=$(dirname "$path")
  while IFS= read -r target; do
    case $target in
      '' | '#'* | [a-zA-Z]*:*) continue ;;
    esac
    file=${target%%#*}
    file=${file#<}
    file=${file%>}
    [ -e "$dir/$file" ] || report "$path" "links to $target, which does not exist"
  done << EOF
$found
EOF
done << EOF
$listing
EOF

exit $status
