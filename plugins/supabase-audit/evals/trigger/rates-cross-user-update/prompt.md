---
description: "Should trigger: turning observed proof into a rated finding"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

Logged in as user A, I sent `PATCH /rest/v1/profiles?id=eq.<user B id>` with `{"role":"admin"}` and got 204; selecting the row afterwards shows `role = admin` for user B. Turn this into a report finding with an OWASP Risk Rating.
