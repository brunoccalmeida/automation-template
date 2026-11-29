#!/bin/sh
# Workspace: a synthetic project generated from this template (fixtures/shop-e2e/base.diff), with this case's mission.diff (the planted defect) applied.
set -eu
here=$(dirname "$0")
exec sh "$here/../build-workspace.sh" "$here/../fixtures/shop-e2e/base.diff" "$here/../fixtures/shop-e2e/issue.md" "$here/mission.diff"
