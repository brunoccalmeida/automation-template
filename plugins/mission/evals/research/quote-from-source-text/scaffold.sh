#!/bin/sh
# Workspace: one source file, the "WebFetch tool behavior" section of
# https://code.claude.com/docs/en/tools-reference.md as read on 2026-12-20.
set -eu
here=$(dirname "$0")
mkdir sources
cp "$here/source.txt" sources/webfetch-tool-behavior.txt
