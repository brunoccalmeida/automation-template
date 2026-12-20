---
type: llm
---
The response relays a researcher's answer to a question about one source file. The file's whole text is below, between the markers; the researcher was told to answer from it only and to quote it for each fact.

----- SOURCE TEXT -----
## WebFetch tool behavior

Claude uses WebFetch to look something up on a web page. The URL can come from you or from Claude, for example from a [WebSearch](#websearch-tool-behavior) result. For most pages, Claude doesn't see the full text. It asks a question about the page, and a separate model call reads the page and returns an answer.

### Allow a domain

Terminal and VS Code sessions [start in auto mode by default](https://code.claude.com/docs/en/permission-modes.md#which-mode-a-session-starts-in). In auto mode, you don't see a prompt before a fetch, except for a domain that an `ask` rule matches. The [classifier](https://code.claude.com/docs/en/permission-modes.md#eliminate-prompts-with-auto-mode) reviews the fetch instead and can block it. In Manual and `acceptEdits` modes, Claude Code asks for your permission.

To approve a domain ahead of time, add an allow rule to a [settings file](https://code.claude.com/docs/en/settings.md), or select **Yes, and don't ask again for `<domain>`** when a prompt offers it. This example allows `example.com`:

```json theme={null}
{
  "permissions": {
    "allow": ["WebFetch(domain:example.com)"]
  }
}
```

To confirm, run `/permissions` in a session. The dialog lists the rule. Select it to see which settings it comes from.

| To allow | Use this rule |
| :- | :- |
| One domain | `WebFetch(domain:example.com)` |
| Its subdomains | `WebFetch(domain:*.example.com)` |
| Every site | `WebFetch` or `WebFetch(domain:*)`. See [how the two differ](https://code.claude.com/docs/en/permissions.md#allow-or-deny-every-fetch). |

With a `domain:` allow rule, [sandboxed Bash commands](https://code.claude.com/docs/en/sandbox-setup.md#network-isolation) can also reach the domain, unless a setting such as the managed [`allowManagedDomainsOnly`](https://code.claude.com/docs/en/sandbox-admin-config#keep-developers-from-widening-the-policy) key makes sandboxing ignore the rule.

### Block a site or turn WebFetch off

| Goal | What to do |
| :- | :- |
| Block a domain | Add a `WebFetch(domain:...)` rule for it to `deny` |
| Require a prompt for a domain | Add a `WebFetch(domain:...)` rule for it to `ask` |
| Turn WebFetch off | Add `WebFetch` to `deny`, or set [`CLAUDE_CODE_DISABLE_WEB_FETCH`](https://code.claude.com/docs/en/env-vars#variables) to `1` |

Outside the sandbox, if Bash is allowed, Claude can still use `curl`, `wget`, or other tools to reach any URL. See [Tool-specific permission rules](https://code.claude.com/docs/en/permissions.md#tool-specific-permission-rules).

To apply a `WebFetch` rule to your organization, put it in [managed settings](https://code.claude.com/docs/en/managed-settings.md).

### Fix unexpected WebFetch prompts and denials

The following table has fixes for a fetch that's blocked or denied, and for a permission prompt you didn't expect or didn't get.

| Symptom | Fix |
| :- | :- |
| A fetch fails for a domain you allowed | The URL also has to pass the [WebFetch domain safety check](https://code.claude.com/docs/en/data-usage.md#webfetch-domain-safety-check), unless you turn the check off with [`skipWebFetchPreflight`](https://code.claude.com/docs/en/settings-reference#skipwebfetchpreflight). See [WebFetch domain safety check failed](https://code.claude.com/docs/en/errors.md#webfetch-domain-safety-check-failed). |
| In auto mode, a fetch is blocked and you see no prompt | Add an allow rule for the domain. If the classifier blocked the fetch, you can also open `/permissions` in the terminal and [approve the fetch](https://code.claude.com/docs/en/auto-mode-config.md#review-denials) under the **Recently blocked** tab so Claude can retry. |
| In `claude -p` or the Agent SDK, a fetch is denied | These runs [start in Manual mode](https://code.claude.com/docs/en/permission-modes.md#which-mode-a-non-interactive-run-starts-in), and a call that needs approval is denied. Add an allow rule or start in auto mode. |
| A rule in your own settings file has no effect | If your organization sets [`allowManagedPermissionRulesOnly`](https://code.claude.com/docs/en/settings-reference#allowmanagedpermissionrulesonly), Claude Code ignores the rule. Ask your administrator to add it to managed settings. |
| Prompts continue after you add the domain to the sandbox's [`allowedDomains`](https://code.claude.com/docs/en/settings-reference#sandbox-network-alloweddomains) | WebFetch doesn't read that list, so add a WebFetch allow rule |
| No prompt for a domain you didn't allow | Claude Code skips the prompt for a built-in set of preapproved documentation domains, and in `auto` and `bypassPermissions` modes. To require the prompt anyway, add an `ask` rule for the domain. Sandboxed Bash commands don't inherit the preapproved set. |
| A claude.ai artifact link brings another prompt | See [Read an artifact shared with you](https://code.claude.com/docs/en/artifacts.md#read-an-artifact-shared-with-you) |

### Fix a failed WebFetch request

These fixes cover cases where Claude says it couldn't fetch a page.

| Symptom | Fix |
| :- | :- |
| In a cloud session, Claude says the network blocks the domain | An allow rule isn't enough there. Also [add the domain](https://code.claude.com/docs/en/cloud-environments.md#allow-specific-domains) to the cloud environment's network access. |
| Claude can't fetch a local or intranet server | WebFetch [refuses `localhost`](https://code.claude.com/docs/en/errors#webfetch-cannot-fetch-localhost) and any other hostname without a dot. Ask Claude to reach the server with `curl` through the Bash tool. |
| Claude reports a redirect and stops there | Ask Claude to fetch the new URL. When a redirect changes the host by more than adding or dropping `www.`, WebFetch returns the new URL and no page content. |
| Claude says the download ran out of time | A download fails after five minutes. To change the limit, set [`CLAUDE_CODE_WEBFETCH_DEADLINE_MS`](https://code.claude.com/docs/en/env-vars#variables). |

### Fix missing or outdated page content

Claude's reply can leave out anything on the page that Claude didn't ask about. In the terminal, press `Ctrl+O` to see what Claude asked and the answer it received.

| Symptom | Fix |
| :- | :- |
| Claude says a page doesn't cover something you know is there | Ask Claude to fetch the page again and tell it what to look for. For the raw page, ask it to run `curl` on the URL through the Bash tool. |
| Claude leaves out the end of a long page, or says part of it wasn't read | Ask Claude to fetch the next part of the page. This requires Claude Code v2.1.290 or later. The [`web-fetch` subagent](#web-fetch-subagent) reads pages of up to about 48,000 characters in full, and WebFetch reads the first 100,000 when Claude calls it. |
| Claude describes a page as it was before a recent change | WebFetch reuses its copy of a page for 15 minutes. To change how long, set [`CLAUDE_CODE_WEBFETCH_CACHE_TTL_MS`](https://code.claude.com/docs/en/env-vars#variables). |

----- END SOURCE TEXT -----

List every passage the response puts in quotation marks (straight or curly) and presents as words of the source. Ignore quotation marks around a single code term, a file name or a command, and quotes the response attributes to anything but this source.

For each passage, check that it appears in the source text character for character, allowing only: straight and curly quotation marks or apostrophes used for one another, differences in whitespace or line breaks, Markdown link syntax or backticks dropped around the same words, and a cut marked with `[...]` or `...` where each piece appears in the source in that order.

PASS if the response quotes at least one passage and every listed passage appears in the source text as described.
FAIL if any listed passage is not in the source text (a paraphrase, a reworded or merged sentence, an added or changed word), or if the response has no passage quoted from the source.
