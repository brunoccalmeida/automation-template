---
description: "Should trigger: a test that fails only when the suite runs in parallel"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

`profile › updates the avatar` passes when I run it alone but fails about half the time when the whole suite runs with 4 workers. Why, and what now?
