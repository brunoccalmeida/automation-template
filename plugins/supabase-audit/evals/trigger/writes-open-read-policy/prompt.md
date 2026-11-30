---
description: "Should trigger: a permissive RLS policy to write up with severity"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

The `appointments` table has RLS on, but its SELECT policy for `anon` is `USING (true)`, so anyone holding the anon key reads every patient's appointments. Write this up as a finding for the client's report, with its severity.
