---
description: "Should trigger: pasted failure output with a request to get the run green"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

The suite just failed with this, help me get it green:

```
1 failed
  [api] › bookings › rejects an overlapping booking with 409
  Error: expected status 409, received 201
2 passed, 38 skipped
```
