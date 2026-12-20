---
description: Every quote comes from the source text it read, not from a paraphrase
tags: [researcher]
max_turns: 10
timeout_seconds: 900
allowed_tools: [Agent, Read]
---

Use the `mission:researcher` agent to answer the question below. Do not answer it yourself and do not pass a `model` parameter to the agent. When it returns, reply with its answer as returned, including its quotes and labels.

Question: The file `sources/webfetch-tool-behavior.txt` in the current directory holds the "WebFetch tool behavior" section of https://code.claude.com/docs/en/tools-reference.md, as read on 2026-12-20. Answer from that file only, without fetching anything: when Claude calls WebFetch, does Claude see the page's full text, and what does the section say to do to get the raw page? Quote the file for each fact.
