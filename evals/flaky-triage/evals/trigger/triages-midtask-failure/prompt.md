---
description: "Should trigger: a failure met while working on an unrelated feature"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

I was adding the CSV export and ran the whole suite: `orders › lists recent orders` failed with a timeout. My change does not touch orders, so I will just run it again and carry on, fine?
