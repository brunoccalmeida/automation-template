---
paths:
  - "copier.yml"
  - "template/**"
  - "tests/**"
  - ".claude/settings.json"
  - ".claude/hooks/**"
  - ".claude/rules/**"
---

# Changes to the template and to its tests

## Files

- A file this repository shares with `template/` (the `ADOPTED` list in [`tests/test_template.py`](../../tests/test_template.py)) is changed in both copies. A new shared file goes in that list too.
- A new path that the core renders also goes in [`template/.prettierignore`](../../template/.prettierignore), or `npm run check` fails in `tests/packs/`.
- A `.jinja` workflow keeps every GitHub expression `${{ }}` inside `{% raw %}`, or Copier renders it.

## Generating and testing

- By hand, run `copier copy` with `--vcs-ref=HEAD`. Without it, Copier renders the latest tag, and the change under test is silently missing.
- `git commit ... 'Copier automated commit for draft changes'` ending in exit 1 means that `git status` lists a file as modified with no content change (seen after its line endings were rewritten; most likely a stale index entry). `git add` that file.
- In Git Bash, a `PATH` entry written `C:/...` breaks the list at the colon: prepend the virtual environment as `/c/...`.
- In Python on Windows, `write_text` writes CRLF: pass `newline="\n"`.
- Undo a mutation of an uncommitted file from a backup copy, not with `git checkout`, which also discards the uncommitted work.

## Proving a rule

- **That a rule file loads:** ask a `claude -p` session to quote a passage of it from its loaded instructions, then repeat with the file moved away, which should give "not loaded".
- **That a deny rule blocks:** run the command with `claude -p --permission-mode bypassPermissions` in a generated project. Deny rules apply in every mode, so the denial comes from the rule. The auto mode classifier may refuse to launch this probe; then the user runs it.

## Dependencies of the `ts-playwright` pack

- Pin the highest version older than the 7-day cooldown, not the one published last: a backport can come out after a higher version (`semver` 5.7.3 came out after 7.8.6).
- When a new advisory turns `test_the_generated_lockfile_has_no_known_vulnerability` red with no change of ours: render `template/package-lock.json.jinja` in the scratchpad (project name replaced), run `npm update <packages> --before=<today minus 7 days>` ([`before`](https://docs.npmjs.com/cli/v11/using-npm/config#before)) and copy it back with the template expression restored, so that only the flagged entries change.
