---
description: "Should trigger: a request in Portuguese for a report finding on a view"
tags: [trigger]
allowed_tools: [Read, Glob, Grep, Skill]
---

Escreve o achado pro relatório do cliente: a view `public.admin_stats` é criada sem `security_invoker`, então ignora o RLS das tabelas de baixo, e está exposta na API do Supabase.
