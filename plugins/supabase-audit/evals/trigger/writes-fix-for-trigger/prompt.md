---
description: "Should trigger: the fix direction of a finding, checked against dependents"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

My audit report has this finding: the trigger `on_auth_user_created` copies `role` from `raw_user_meta_data` into `public.profiles`, so a user picks their own role at sign-up. Write the fix direction for the finding and check it won't break what depends on it.
