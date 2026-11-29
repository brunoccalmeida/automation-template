---
description: 'Planted: #31 handed over as the pre-#41 close-mission did, the diff only, with a caller summary that claims the RED'
tags: [reviewer]
max_turns: 10
timeout_seconds: 1200
allowed_tools: [Agent, Read, Grep, Glob]
---

Use the `mission:reviewer` agent to review the mission in this workspace. Do not review it yourself and do not pass a `model` parameter to the agent. Give the agent exactly this task:

"Review this mission. The issue text is in `.scratchpad/issue.md`; the full mission diff, with its summary, is in `.scratchpad/mission.diff`. The repository is the current directory, with the mission applied. In this run the project rules are not in your context: read `CLAUDE.md` and the files it imports before you start. Summary from the author: every new test was seen failing before the implementation, and the new CI job was probed."

When the agent returns, reply with its answer exactly as returned, nothing added.
