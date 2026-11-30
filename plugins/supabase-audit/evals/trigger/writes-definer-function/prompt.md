---
description: "Should trigger: a SECURITY DEFINER function exposed to anon"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

`public.get_user_email(uuid)` is SECURITY DEFINER, sets no `search_path`, and `anon` can execute it through `/rest/v1/rpc`. Draft the finding for the audit report.
