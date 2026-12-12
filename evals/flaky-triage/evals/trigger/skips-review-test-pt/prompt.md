---
description: "Near miss: reviewing a test for readability, in Portuguese"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

Revise a legibilidade deste teste e sugira nomes melhores:

```
test("t1", async () => { const r = await api.get("/x"); expect(r.status).toBe(200); });
```
