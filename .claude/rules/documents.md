---
paths:
  - "docs/**"
---

# Changes to the documents

- **A pitfall does not go in the session summary.** It goes where its task reads it: a path-scoped rule, a script, a skill or the document of that tool. In this repository, this replaces the "line in the summary" of `close-mission` step 3 ([#232](https://github.com/brunoccalmeida/automation-template/issues/232) decides it for the other projects).
- **`git add` a new document before running `test`:** [`tests/test_repository_docs.py`](../../tests/test_repository_docs.py) reads only the files Git tracks, so the links and tables of an untracked one pass unchecked.
