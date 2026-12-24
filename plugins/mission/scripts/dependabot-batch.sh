#!/bin/sh
# Reads the open Dependabot pull requests for /mission:ship-dependabot (#209).
#
#   dependabot-batch.sh list <main-branch> <gate>
#     Every open Dependabot pull request into the branch, one fact per line:
#     "#<n><TAB><fact><TAB><value>". Nothing printed: there is none.
#   dependabot-batch.sh check <approved-list> <n>
#     <approved-list> has the lines above of the pull requests the user approved.
#     Run right before the merge: reads the pull request again and prints its
#     head, its updates and one "stop" line for each reason the approval of
#     the table does not cover it: a major version, a commit that is not
#     Dependabot's, versions other than the approved ones. A stop line names
#     the versions or the commit it is about, so the approval of one never
#     covers the next.
#
# Exit 0: read, and for check nothing stops it. Exit 1: check found a stop.
# Exit 2: wrong arguments, a pull request outside the list, or a read that
# failed; nothing on stdout then, so a partial read never looks complete.
#
# What it cannot tell is a stop, never a pass. Needs sh, awk and gh.

say() {
  printf 'dependabot-batch: %s\n' "$*" >&2
}

usage() {
  say "usage: dependabot-batch.sh list <main-branch> <gate> | check <approved-list> <n>"
  exit 2
}

# Versions come from the text of Dependabot's commit message (dependabot-core,
# message_builder.rb): "Bumps [x](url) from A to B." and, in a group, one
# "Updates `x` from A to B" each. A group's title has no versions, and the
# metadata's dependency-version can lag behind the text (seen in
# supabase-app-hardening#181), so only its names and update-type are used.
# A commit is Dependabot's when it has its login and a verified signature.
# shellcheck disable=SC2016 # a jq program: $ and ` are its own
facts='
def dependabot: .author.login == "dependabot[bot]" and .commit.verification.verified;
def major: [capture("^v?(?<n>[0-9]+)([.+-]|$)").n][0];
def name: sub("^\\[(?<n>[^\\]]+)\\]\\(.*$"; "\(.n)");
def shown: "\(.name) \(.from // "?") -> \(.to)";
[.[] | select(dependabot) | .commit.message] as $messages
| ([$messages[] | split("\n---\n")[0]] | join("\n")) as $text
| ([$text | scan("(?m)^Updates `([^`]+)` (?:from (\\S+) )?to (\\S+)$")]
   + [$text | scan("(?m)^Bumps (.+?) from (\\S+) to (\\S+?)\\.(?: .*)?$")]
   | map({name: (.[0] | name), from: .[1], to: .[2]}) | unique) as $updates
| ([$text | scan("(?m)^Removes `([^`]+)`")[0]] | unique) as $removed
| ([$messages[] | scan("(?m)^- dependency-name: \"?([^\"\\r\\n]+)")[0]] | unique) as $named
| ($updates | map(select((.from // "" | major) == null or (.to | major) == null))) as $unknown
| (.[-1].sha // error("no commits")) as $head
| ($updates - $unknown | map(select((.from | major) != (.to | major)))) as $majors
| ["head", $head],
  ($updates[] | ["update", shown]),
  ($removed[] | ["update", "\(.) removed"]),
  ($majors[] | ["stop", "major version: \(shown)"]),
  (select($majors == [] and any($messages[]; test("update-type: version-update:semver-major")))
   | ["stop", "major version, by Dependabot'\''s metadata (at \($head))"]),
  ($unknown[] | ["stop", "version not comparable: \(shown)"]),
  (select($updates == [] or (($updates | map(.name)) + $removed | unique | length) < ($named | length))
   | ["stop", "Dependabot'\''s message does not state every version (at \($head))"]),
  (.[] | select(dependabot | not)
   | ["stop", "commit not from Dependabot: \(.sha) \(.commit.message | split("\n")[0] // "")"])
| join("\t")'

# The body carries the release notes, where a security fix may be the only
# place that says so. The part Dependabot adds under them names
# vulnerabilities in every update, so it is cut first. The `// ""` after a
# split is for an empty text: from gojq 0.12.20 (gh 2.107.0) on, it has no [0].
# shellcheck disable=SC2016
notes='
(.body // "" | split("\n[![Dependabot compatibility score]")[0] // ""
  | split("\nDependabot will resolve any conflicts with this PR")[0] // "") as $body
| ([$body | scan("GHSA(?:-[0-9a-z]{4}){3}|CVE-[0-9]{4}-[0-9]+")] | unique) as $ids
| ["title", .title],
  (if $ids != [] then ["security", ($ids | join(", "))]
   elif $body | test("(?i)vulnerab|security (fix|release|update|advisor)")
   then ["security", "no advisory ID, but the text speaks of a vulnerability or a security fix"]
   else empty end),
  (if $body | test("\\(truncated\\)|_Description has been truncated_")
   then ["notes", "cut short in the pull request; read them at the source"] else empty end)
| join("\t")'

read_facts() {
  gh api "repos/{owner}/{repo}/pulls/$1/commits?per_page=100" --jq "$facts"
}

# Prefix each line of stdin with the pull request's number
label() {
  awk -v n="$1" '{ print "#" n "\t" $0 }'
}

updates_of() {
  awk -F '\t' '$2 == "update" { printf "%s%s", sep, $3; sep = ", " }'
}

list() {
  numbers=$(gh api --paginate --method GET "repos/{owner}/{repo}/pulls" \
    -f state=open -f base="$1" -f per_page=100 \
    --jq '.[] | select(.user.login == "dependabot[bot]") | .number') || {
    say "could not read the open pull requests"
    exit 2
  }
  all=
  for n in $numbers; do
    about=$(gh api "repos/{owner}/{repo}/pulls/$n" --jq "$notes") &&
      state=$(read_facts "$n") &&
      sha=$(printf '%s\n' "$state" | awk -F '\t' '$1 == "head" { print $2 }') &&
      gate=$(gh api --method GET "repos/{owner}/{repo}/commits/$sha/check-runs" -f check_name="$2" \
        --jq '[.check_runs[] | select(.status == "completed")][0].conclusion // "pending"') || {
      say "could not read #$n"
      exit 2
    }
    all="$all$(printf '%s\n%s\ngate\t%s\n' "$about" "$state" "$gate" | label "$n")
"
  done
  printf '%s' "$all"
}

check() {
  [ -f "$1" ] && [ -r "$1" ] || {
    say "could not read the approved table: $1"
    exit 2
  }
  approved=$(awk -F '\t' -v n="#$2" '$1 == n' "$1")
  [ -n "$approved" ] || {
    say "#$2 is not in the approved table; it needs a table of its own"
    exit 2
  }
  state=$(read_facts "$2") || {
    say "could not read #$2"
    exit 2
  }
  state=$(printf '%s\n' "$state" | label "$2")
  was=$(printf '%s\n' "$approved" | updates_of)
  now=$(printf '%s\n' "$state" | updates_of)
  if [ "$was" != "$now" ]; then
    state=$(printf '%s\n#%s\tstop\tchanged after the approval: was %s; now %s' \
      "$state" "$2" "${was:-not stated}" "${now:-not stated}")
  fi
  printf '%s\n' "$state"
  ! printf '%s\n' "$state" | awk -F '\t' '$2 == "stop" { found = 1 } END { exit !found }'
}

case "$1:$#" in
  list:3) list "$2" "$3" ;;
  check:3) check "$2" "$3" ;;
  *) usage ;;
esac
