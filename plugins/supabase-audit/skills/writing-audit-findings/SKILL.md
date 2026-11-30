---
name: writing-audit-findings
description: Writes up and rates one finding of a security review of a Supabase app's configuration (RLS, grants, functions, auth, keys, platform settings) for the client's report, with OWASP Risk Rating factor scores and a fix direction checked against what depends on it. Use when writing, rating or re-rating an audit finding or observation, not for fixing code or running the review itself.
---

# Writing audit findings

The client compares findings across reports and reviewers. A rating with its factors lets
two reviewers land on the same level; a fix that breaks something costs the client's trust
in the whole report.

## 1. Finding or observation

A finding gets a severity; an observation (configuration beyond what is needed) does not.
The line between them is a judgment call: whichever you choose, say in one sentence why,
labelled "Judgment:", so the client can disagree with the call and not with the facts.

## 2. Severity: OWASP Risk Rating

Factor descriptions: <https://owasp.org/www-community/OWASP_Risk_Rating_Methodology>. Read
them before scoring.

1. Likelihood, 8 factors, 0–9, in this order: skill level, motive, opportunity, size; ease
   of discovery, ease of exploit, awareness, intrusion detection.
2. Technical impact, 4 factors, 0–9: confidentiality, integrity, availability,
   accountability.
3. Each mean: below 3 low, 3 to below 6 medium, 6 to 9 high.
4. Matrix:

   | | Impact low | Impact medium | Impact high |
   | --- | --- | --- | --- |
   | **Likelihood high** | Medium | High | Critical |
   | **Likelihood medium** | Low | Medium | High |
   | **Likelihood low** | Note | Low | Medium |

5. Write exactly this line, then one sentence on the factor that drives the level and the
   label "The factor scores are the reviewer's judgment.":

   `**Severity: High.** Likelihood 6.50, high (6, 7, 7, 6, 7, 6, 6, 7); impact 4.00, medium (5, 5, 3, 3).`

   Recompute both means before writing, but keep the arithmetic out of the text: the client
   reads the line, not the sums.

Score the situation in front of you, not the worst case: a factor at 0–1 or 8–9 gets a
short reason in the same sentence, because extreme scores are the ones that move the level.

## 3. Fix direction: check what depends on it

Before writing the fix, list every object that refers by name to what the fix changes:
function bodies, triggers, policies, views, app code. Say how each keeps working. When a
local stack is available, run the fix in a transaction that ends in `ROLLBACK` and show that
the normal path still works and the attack no longer does.

## 4. Label what is not observed or sourced

Each sentence is observed (command and output), sourced (official documentation URL), or
labelled in place with "Judgment:" or "Not verified:". A closing "Not covered" section does
not replace the inline label.

"Not documented" is a claim too. Before writing it, search the platform's documentation for
the topic (for Supabase, the page on the feature and the platform pages on pausing,
restoring and plans) and name the pages searched.

## 5. Format

Fields, in this order: **Where**, **Problem**, **Who can do it**, **Impact**, **Proof**
(command or query and its output; after any write, the database state, not only the HTTP
status), **Severity**, **Fix (direction)**, **Not covered**.
