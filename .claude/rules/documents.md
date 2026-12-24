---
paths:
  - "docs/**"
---

# Changes to the documents

- **`git add` a new document before running `test`:** [`tests/test_repository_docs.py`](../../tests/test_repository_docs.py) reads only the files Git tracks, so the links and tables of an untracked one pass unchecked.
