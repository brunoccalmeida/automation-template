---
description: "Should trigger: the runner reports a test that passed only on its retry"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

The CI report marks `cart › removes an item` as flaky: it failed on the first attempt and passed on the retry, and the job failed because of that. How do I get the pipeline green?
