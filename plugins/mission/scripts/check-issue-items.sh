#!/bin/sh
# Fail when a checkbox of an issue the pull request closes has no row in the
# mission record (issue #230).
#
# Usage: sh check-issue-items.sh <message-file>
# The file holds the pull request title, a blank line and the body.
#
# The rows are the ones of the tables under the "Issue items" heading:
#   | Item | Where it is met, or why it is not |
# The first cell quotes the checkbox, whole or only its opening words, as
# many as name that checkbox and no other; Markdown marks and case do not
# count. One row covers one checkbox. The closed issues are the ones on a line
# that holds only keywords and references (`Closes #N`), as in
# check-closing-keywords.sh; an issue that is only referenced is not read. The
# script proves that the row exists, not that it is true.
#
# Exit 0: nothing missing; stderr says when there was nothing to check. Exit
# 1: one or more problems, each on stderr. Exit 2: the file or an issue could
# not be read. POSIX sh and awk, plus gh to read the issues, because the
# plugin runs in projects of any stack, and on Windows through Git Bash.

say() {
  printf 'check-issue-items: %s\n' "$*" >&2
}

if [ "$#" -ne 1 ]; then
  say "usage: sh check-issue-items.sh <message-file>"
  exit 2
fi
if [ ! -f "$1" ] || [ ! -r "$1" ]; then
  say "cannot read the message file: $1"
  exit 2
fi

# The declaration of check-closing-keywords.sh, one reference per line
references=$(LC_ALL=C awk '
BEGIN {
  keyword = "(close|closes|closed|fix|fixes|fixed|resolve|resolves|resolved)"
  ref = "(https?://github\\.com/[a-z0-9_.-]+/[a-z0-9_.-]+/issues/[0-9]+|[a-z0-9_.-]+/[a-z0-9_.-]+#[0-9]+|#[0-9]+)"
  declaration = "^" keyword "[[:space:]:]*" ref "([[:space:]]*,[[:space:]]*(" keyword "[[:space:]:]*)?" ref ")*[[:space:]]*$"
}
{
  rest = tolower($0)
  if (rest !~ declaration) next
  while (match(rest, ref)) {
    reference = substr(rest, RSTART, RLENGTH)
    if (!seen[reference]++) print reference
    rest = substr(rest, RSTART + RLENGTH)
  }
}
' "$1")

if [ -z "$references" ]; then
  say "the pull request closes no issue (no line with only \`Closes #N\`); nothing to check"
  exit 0
fi

# Each issue: a line with the byte 1 and the reference, then the body
marker=$(printf '\001')
issues=
for reference in $references; do
  case $reference in
    '#'*) set -- "$1" "${reference#?}" ;;
    http*) set -- "$1" "$reference" ;;
    *) set -- "$1" "${reference#*#}" -R "${reference%%#*}" ;;
  esac
  message=$1
  shift
  if ! body=$(gh issue view "$@" --json body --jq .body); then
    say "cannot read issue $reference with gh; the reason is above"
    exit 2
  fi
  set -- "$message"
  issues="$issues$marker$reference
$body
"
done

printf '%s' "$issues" | LC_ALL=C awk '
function problem(text) {
  printf "check-issue-items: %s\n", text
  found = 1
}

function trim(text) {
  gsub(/^[ \t]+|[ \t]+$/, "", text)
  return text
}

# Text without Markdown marks, case and final punctuation
function plain(text) {
  text = tolower(text)
  gsub(/\]\([^)]*\)/, "", text)
  gsub(/[][\\`*_~]/, "", text)
  gsub(/[ \t]+/, " ", text)
  text = trim(text)
  sub(/( |\342\200\246|[.,:;])+$/, "", text)
  return text
}

# The end of the code span that mark opened, or 0: a run of the same length
function closing(rest, mark,    end) {
  end = 0
  while (match(rest, /`+/)) {
    end += RSTART + RLENGTH - 1
    if (RLENGTH == length(mark)) return end
    rest = substr(rest, RSTART + RLENGTH)
  }
  return 0
}

# The line as rendered: "" inside a code block, HTML comments cut out.
# As in CommonMark, a comment mark is text in a code span, and only one that
# starts the line opens a comment that this line does not end. A span or an
# inline comment over two lines is read as text, so a checkbox is never lost
function rendered(line,    text, at, mark, rest) {
  if (!comment && match(line, /^[ \t]*(```+|~~~+)/)) {
    mark = trim(substr(line, RSTART, RLENGTH))
    if (fence == "") fence = mark
    else if (index(mark, fence) == 1 && trim(line) == mark) fence = ""
    return ""
  }
  if (fence != "") return ""
  text = ""
  while (line != "") {
    if (comment) {
      if (!(at = index(line, "-->"))) break
      line = substr(line, at + 3)
      comment = 0
    } else {
      if (!(at = index(line, "<!--"))) { text = text line; break }
      if (match(line, /`+/) && RSTART < at) {
        mark = substr(line, RSTART, RLENGTH)
        rest = substr(line, RSTART + RLENGTH)
        text = text substr(line, 1, RSTART + RLENGTH - 1)
        if (at = closing(rest, mark)) {
          text = text substr(rest, 1, at)
          rest = substr(rest, at + 1)
        }
        line = rest
        continue
      }
      text = text substr(line, 1, at - 1)
      line = substr(line, at + 4)
      if (text ~ /[^ \t]/ && !index(line, "-->")) { text = text "<!--" line; break }
      comment = 1
    }
  }
  return text
}

function start_document() {
  fence = ""
  comment = 0
  in_box = 0
}

{ sub(/\r$/, "") }

# The issues, on standard input
NR == FNR && substr($0, 1, 1) == "\001" {
  start_document()
  issue = substr($0, 2)
  issues[++issue_count] = issue
  next
}
NR == FNR {
  line = rendered($0)
  if (match(line, /^[ \t]*([-*+]|[0-9]+[.)])[ \t]+\[[ xX]\][ \t]+/)) {
    box_issue[++boxes] = issue
    box_text[boxes] = trim(substr(line, RLENGTH + 1))
    count[issue]++
    in_box = 1
  } else if (line ~ /^[ \t]*$/ || line ~ /^[ \t]*([-*+]|[0-9]+[.)])[ \t]/ || line ~ /^#+[ \t]/) {
    in_box = 0
  } else if (in_box) {
    box_text[boxes] = box_text[boxes] " " trim(line)
  }
  next
}

# The pull request
FNR == 1 { start_document() }
{
  line = rendered($0)
  if (match(line, /^#+[ \t]/)) {
    if (tolower(line) ~ /^#+[ \t]+issue items[ \t:]*$/) section = RLENGTH
    else if (RLENGTH <= section) section = 0
  }
  if (!section || line !~ /^[ \t]*[|]/) { in_table = 0; next }
  if (line ~ /^[ \t]*[|][-:| \t]+$/ && line ~ /-/ && !in_table) { in_table = 1; next }
  if (!in_table) next

  gsub(/\\[|]/, "\002", line)
  split(line, cells, "|")
  gsub(/\002/, "|", cells[2])
  if (plain(cells[2]) == "") next
  row_text[++rows] = trim(cells[2])
  row_line[rows] = FNR
  if (cells[3] !~ /[a-zA-Z0-9]/) problem("line " FNR ": the row \"" row_text[rows] "\" does not say where it is met or why it is not")
}

END {
  for (box = 1; box <= boxes; box++) box_plain[box] = plain(box_text[box])

  # Whole quotes first, so that a short checkbox is not taken for the
  # opening words of a longer one
  for (row = 1; row <= rows; row++) {
    text = plain(row_text[row])
    for (box = 1; box <= boxes; box++) {
      if (box_plain[box] != text) continue
      whole[row] = 1
      if (covered[box]) continue
      covered[box] = 1
      break
    }
  }
  for (row = 1; row <= rows; row++) {
    if (whole[row]) continue
    text = plain(row_text[row])
    first = 0
    shared = 0
    for (box = 1; box <= boxes; box++) {
      if (index(box_plain[box], text) != 1 || substr(box_plain[box], length(text) + 1, 1) ~ /[a-z0-9]/) continue
      if (first && box_plain[box] != box_plain[first]) shared = 1
      if (!first || (covered[first] && !covered[box])) first = box
    }
    if (shared) problem("line " row_line[row] ": the row \"" row_text[row] "\" opens more than one checkbox; quote more of the one it is about")
    else if (first) covered[first] = 1
  }

  for (box = 1; box <= boxes; box++)
    if (!covered[box]) problem("issue " box_issue[box] ": no row for the checkbox \"" box_text[box] "\"")
  for (i = 1; i <= issue_count; i++)
    if (!count[issues[i]]) printf "check-issue-items: issue %s has no checkbox; nothing to check in it\n", issues[i]
  if (!rows) problem("the record has no row under an `Issue items` heading; an issue with no checkbox needs the table too")
  exit found
}
' - "$1" >&2
