#!/bin/sh
# Fail when the mission record does not say why a defect escaped the tests
# (issue #206).
#
# Usage: sh check-escape-fields.sh <message-file>
# The file holds the pull request title, a blank line and the body.
#
# In the Fixed and False negatives lists, each entry of class logic-gap or
# red-not-seen reads
#   missed: <condition>; stage: <stage>; class: <class>; action: <action>
# with the values below, and "the reviewer caught it" alone is no reason for
# "action: none". A False negatives list that is not "none" needs a class,
# or the check could not tell whether the fields are due. The script proves
# that the question was answered, not that the answer is good.
#
# Exit 0: complete. Exit 1: one or more problems, each on stderr. Exit 2:
# unusable input. POSIX sh and awk only, because the plugin runs in projects
# of any stack, and on Windows through Git Bash.

say() {
  printf 'check-escape-fields: %s\n' "$*" >&2
}

if [ "$#" -ne 1 ]; then
  say "usage: sh check-escape-fields.sh <message-file>"
  exit 2
fi
if [ ! -f "$1" ] || [ ! -r "$1" ]; then
  say "cannot read the message file: $1"
  exit 2
fi

LC_ALL=C awk '
function problem(text) {
  printf "check-escape-fields: %s\n", text
  found = 1
}

# The value of the last "<name>: value;" in text, or "" when there is none
function field(text, name,    value) {
  if (!match(text, ".*(^|[^a-z-])" name ":[ ]*")) return ""
  value = substr(text, RLENGTH + 1)
  sub(/[;,. ].*$/, "", value)
  return value
}

function check_entry(before, class, after,    where, missed, stage, reason) {
  where = "line " item_line ": the `" class "` entry"
  missed = field(before, "missed")
  stage = field(before, "stage")
  if (missed == "") problem(where " has no `missed:` (" conditions ")")
  else if (index(" " conditions " ", " " missed " ") == 0) problem(where " has `missed: " missed "`; use one of: " conditions)
  if (stage == "") problem(where " has no `stage:` (" stages ")")
  else if (index(" " stages " ", " " stage " ") == 0) problem(where " has `stage: " stage "`; use one of: " stages)

  if (!match(after, /^ *([(][^)]*[)])? *; *action: */)) {
    problem(where " has no `action:` after the class")
    return
  }
  reason = substr(after, RLENGTH + 1)
  # Another entry on the same item: the reason ends with its sentence
  if (reason ~ /(^|[^a-z-])class: *[a-z-]/) sub(/[.;].*$/, "", reason)
  if (reason ~ /^none[:,. ]*$/ || reason ~ /^none[:, ]+(the )?reviewer (caught|found) (it|this)[. ]*$/ || reason ~ /^none[:, ]+(caught|found) by the reviewer[. ]*$/)
    problem(where " has `action: none` with no reason, or only that the reviewer caught it; say why the stage that missed it does not change")
}

# One list item, its wrapped lines joined; it may hold several entries
function check_item(    rest, before, class) {
  rest = item
  item = ""
  gsub(/`/, "", rest)
  while (match(rest, /(^|[^a-z-])class: *[a-z-]+/)) {
    before = substr(rest, 1, RSTART)
    class = substr(rest, RSTART, RLENGTH)
    sub(/^.*class: */, "", class)
    rest = substr(rest, RSTART + RLENGTH)
    classes[list]++
    if (class == "logic-gap" || class == "red-not-seen") check_entry(before, class, rest)
  }
}

BEGIN {
  conditions = "input timing environment empty-check judgment"
  stages = "plan test self-check gate"
}

{
  sub(/\r$/, "")
  line = tolower($0)

  # HTML comments: the pull request template quotes the format in one
  text = ""
  while (line != "") {
    if (comment) {
      if (!(at = index(line, "-->"))) break
      line = substr(line, at + 3)
      comment = 0
    } else {
      if (!(at = index(line, "<!--"))) { text = text line; break }
      text = text substr(line, 1, at - 1)
      line = substr(line, at + 4)
      comment = 1
    }
  }
  line = text

  if (match(line, /^(#+ +|([-*] +)?[*][*])(self-check|fixed|false positives|false negatives)([^a-z-]|$)/)) {
    heading = substr(line, 1, RLENGTH)
    line = substr(line, RLENGTH + 1)
    check_item()
    sub(/^[:*]+/, "", line)
    list = ""
    if (heading ~ /fixed/) list = "Fixed"
    if (heading ~ /false negatives/) list = "False negatives"
    if (list != "") seen[list] = 1
    item_line = NR
  } else if (line ~ /^#+ /) {
    check_item()
    list = ""
  } else if (line ~ /^ *[-*] /) {
    check_item()
    item_line = NR
  }
  if (list == "") next
  sub(/^ +/, "", line)
  item = item " " line
  content[list] = content[list] " " line
}

END {
  check_item()
  if (!seen["Fixed"]) problem("the record has no `Fixed` list")
  if (!seen["False negatives"]) problem("the record has no `False negatives` list")
  else if (content["False negatives"] !~ /^[^a-z]*none([^a-z]|$)/ && !classes["False negatives"])
    problem("the False negatives list is not \"none\" and has no `class:`; end each item with its class and action")
  exit found
}
' "$1" >&2
