---
paths:
  - ".github/workflows/**"
  - ".github/dependabot.yml"
  - "template/.github/**"
  - "tools/**"
---

# Changes to CI, Dependabot and the pinned tools

- **A new version of the Claude Code CLI** is reviewed before its `allowScripts` approval: `npm pack` both versions into the scratchpad, `diff -r` the packages (`install.cjs` is what `postinstall` runs), and check that the lockfile resolves only from `registry.npmjs.org`.
- **A Dependabot failure** shows only in its own runs: `gh run list --workflow "Dependabot Updates"`.
- **A probe with a fake secret** runs on a throwaway clone, never on the mission branch: gitleaks scans every commit of the pull request.
- **To audit a generated project's workflows and `dependabot.yml` locally,** install zizmor from PyPI (`pip install zizmor==<version>`, the version in `core-checks.yml`).
- **What is bumped by hand** is in [ADR 0016](../../docs/adr/0016-dependabot-for-the-pinned-ci-tools.md), decision 4, and [ADR 0020](../../docs/adr/0020-dependabot-bumps-the-template-workflow-copies.md).
