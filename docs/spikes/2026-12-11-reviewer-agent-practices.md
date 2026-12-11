# Spike: how current practice builds and evaluates AI code reviewers, compared with `mission:reviewer`

- **Issue:** #154
- **Date:** 2026-12-11
- **Timebox:** one session; research only, no change to [`reviewer.md`](../../plugins/mission/agents/reviewer.md) or to the eval suite

## Question

Does current practice in building and evaluating AI code reviewers, skills included, offer a change to `mission:reviewer` or to its eval suite that is worth measuring? Each candidate change has to come out as a hypothesis, with the eval arm that would test it.

## What was tried

This was desk research, with no experiments run. Six `mission:researcher` subagents worked in parallel, one per area of the issue plus one on the role of review next to tests. Each finding was cross-checked in a second round.

- **Areas covered:**
  - the documentation of the tool in use (Claude Code and Anthropic);
  - products that ship an AI reviewer;
  - measured results in papers and engineering reports;
  - practices for evaluating a reviewer;
  - skills and other modular knowledge;
  - human code review and test automation, as the context for the reviewer's role.
- **Read dates:** every source was read on 2026-12-11.
- **Source rule:** the user asked for full articles from trustworthy sources only. A source counted only when its full text was read; search-result snippets and abstracts did not count. Accepted sources:
  - **Official documentation:** a product's own documentation about its own behavior.
  - **Peer-reviewed:** papers whose venue was checked on the conference program, the paper's printed header or the publisher's page.
  - **Preprint:** arXiv papers by identifiable authors.
  - **Vendor:** a company's engineering post about its own system.
- **Excluded:** aggregators, SEO glossaries, forums, Product Hunt and AI-written research sites. A first round had relied on some of these; they were dropped.
- **How texts were read:** HTML pages went through WebFetch, which returns model-processed text, so quotes from HTML pages should be checked against the page before they are reused verbatim. PDFs were extracted with `pdftotext` (poppler, Git for Windows build) and read in full.
- **Not reachable:**
  - Cursor's Bugbot documentation at `cursor.com/docs/bugbot` answered with a 308 redirect to another domain (`docs.grok.com`), which was not followed, so only Cursor's blog is used.
  - The bundled `/code-review` prompt is not published.

Labels used below: **[doc]** official documentation, **[peer]** peer-reviewed (venue checked), **[preprint]**, **[vendor]** a company's claim about its own product, **[judgment]** this report's own reading.

## Findings

### 1. The tool in use: Claude Code and Anthropic

**Subagents and skills:**
- [doc] A subagent's `skills` field preloads "the full skill content", not only the description. The field "controls which skills are preloaded, not which skills the subagent can access": a subagent with the `Skill` tool can still invoke project, user and plugin skills. ([sub-agents](https://code.claude.com/docs/en/sub-agents.md))
- [doc] Plugin subagents ignore `hooks`, `mcpServers`, `permissionMode` and `initialPrompt`; the `skills` row carries no such note. (same page)
- [doc] The docs do not say how a plugin skill is named in `skills:`, or whether a plugin agent can preload a skill from its own plugin or from another one. They show only bare names.
- [doc] `/security-review` is reachable through the `Skill` tool. ([skills](https://code.claude.com/docs/en/skills.md))
- [judgment] The reviewer has `tools: Read, Grep, Glob`, so it has no `Skill` tool and cannot invoke a skill on demand.

**Managed Code Review** ([code-review](https://code.claude.com/docs/en/code-review.md)):
- [doc] It runs in four stages:
  - **Find:** "several agents examine the diff and the surrounding code in parallel".
  - **Verify:** "checks the candidate findings against the code and filters out false positives".
  - **Rank:** deduplicates and ranks by severity (Important, Nit, Pre-existing).
  - **Post.**
- [doc] It reads "without building or running your code". "By itself, a review doesn't approve or block the pull request." "A review with no findings doesn't mean your code is error-free or secure."

**`REVIEW.md`** ([code-review-customize](https://code.claude.com/docs/en/code-review-customize.md)):
- [doc] The finding agents and the verifying agents both receive it.
- [doc] Suggested content:
  - a "Do not report" list ("Anything CI already enforces");
  - "Always check" rules;
  - evidence requirements ("behavior claims need a `file:line` citation");
  - a cap on nits.
- [doc] It can `@`-include files, a `SKILL.md` among them, but a plugin or bundled skill has to be copied next to it.

**Local `/code-review`** ([code-review-local](https://code.claude.com/docs/en/code-review-local.md)):
- [doc] At `low` effort it "reports the findings it's most confident in, so you see fewer false positives"; from `medium` up it "broadens coverage".
- [doc] It follows `CLAUDE.md` and the root `REVIEW.md`.
- [doc] The docs name "your own reviewer, as a subagent or skill" as a supported alternative.

**Official `code-review` plugin** ([claude-plugins-official/plugins/code-review](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/code-review)):
- [doc] Its command:
  - runs four parallel review agents (two check `CLAUDE.md` compliance, two look for bugs);
  - adds one validation subagent per issue;
  - scores confidence from 0 to 100 and reports from 80 up.
- [doc] It filters out pre-existing issues, nitpicks, "issues linters catch" and general quality issues not in `CLAUDE.md`. Its bar: "If you are not certain an issue is real, do not flag it."
- [doc] It reaches its modular knowledge through path-scoped `CLAUDE.md` files, not skills.

**`/security-review` GitHub Action** ([claude-code-security-review](https://github.com/anthropics/claude-code-security-review)):
- [doc] "False Positive Filtering" is a separate stage, with its own model call.

**`/eval-builder`** (public beta, [eval-builder](https://code.claude.com/docs/en/eval-builder.md)):
- [doc] It scores `/code-review`, not custom subagents.
- [doc] It runs three reviews per PR on past bug-introducing and healthy PRs, and reports Recall and Noise.
- [doc] Its recommended test set is at least 20 bug PRs and as many healthy ones. It holds out about a third as a final check, and reports whether a score change is "more than chance".

**Anthropic's guidance on agents and evals:**
- [doc] "find the simplest solution possible, and only increasing complexity when needed." ([building-effective-agents](https://www.anthropic.com/engineering/building-effective-agents))
- [vendor] "Test both the cases where a behavior should occur and where it shouldn't. One-sided evals create one-sided optimization." "You won't know if your graders are working well unless you read the transcripts and grades from many trials." ([demystifying-evals](https://www.anthropic.com/engineering/demystifying-evals-for-ai-agents))
- [vendor] Same post: saturation is when "an agent passes all of the solvable tasks, leaving no room for improvement."
- [doc] "Use a grader model with thinking on." An example code comment adds: "Generally best practice to evaluate with a different model from the one used to generate the evaluated output." ([develop-tests](https://platform.claude.com/docs/en/test-and-evaluate/develop-tests))

### 2. Products that ship an AI reviewer

Every number in this section is a **[vendor]** claim. No product publishes an independent measurement, and the only comparison across vendors (Bugbot against Greptile) is Cursor's own.

| Product | Agents | Verification before posting | Severity | Repository rules | Source |
| --- | --- | --- | --- | --- | --- |
| Claude Code Review | several, in parallel | Verify stage | Important / Nit / Pre-existing | `CLAUDE.md`, `REVIEW.md` | [doc](https://code.claude.com/docs/en/code-review.md) |
| GitHub Copilot | not documented; the Max level uses "multiple high-reasoning models" | not documented | not documented | `copilot-instructions.md`, path-scoped `*.instructions.md` (`applyTo`), `AGENTS.md`, `CLAUDE.md`, skills | [doc](https://docs.github.com/en/copilot/concepts/agents/code-review), [doc](https://docs.github.com/en/copilot/how-tos/use-copilot-agents/request-a-code-review/configure-coding-guidelines) |
| CodeRabbit | "Separate AI agents handle different steps" | shell checks (grep, ast-grep) generated "before commenting"; 50+ linters fed in as hints | five levels | `.coderabbit.yaml` path instructions, `AGENTS.md`, learnings | [doc](https://docs.coderabbit.ai/guides/code-review-overview), [vendor](https://www.coderabbit.ai/blog/how-coderabbit-delivers-accurate-ai-code-reviews-on-massive-codebases) |
| Cursor Bugbot | 8 parallel passes, later "fully agentic" | majority vote (single-pass findings dropped), validator model, deduplication against earlier runs | not documented | learned rules (docs unreachable) | [vendor](https://cursor.com/blog/building-bugbot), [vendor](https://cursor.com/blog/bugbot-learning) |
| OpenAI Codex | not documented | not documented | "flags only P0 and P1 issues" | `## Code Review Rules` in the nearest `AGENTS.md` | [doc](https://learn.chatgpt.com/docs/third-party/github.md) |
| Qodo | parallel specialists plus a judge | the judge "drops low-confidence items" and deduplicates | ranked, with thresholds | rules system, `best_practices.md` ("under about 800 lines") | [doc](https://docs.qodo.ai/code-review), [doc](https://docs.qodo.ai/governance/rule-enforcement/without-rule-system/best-practices.md) |
| Greptile | not documented | comment types suppressed after being ignored; "Logic errors … never suppressed" | per rule | `.greptile/` (scoped, cascading rules) | [doc](https://www.greptile.com/docs/code-review-bot/custom-context.md), [doc](https://www.greptile.com/docs/how-greptile-works/memory-and-learning.md) |
| Graphite | not published | not published | not published | UI rules and file-based rules; exclusions | [doc](https://graphite.com/docs/ai-review-customization.md) |
| Gemini Code Assist | not documented | not documented | `comment_severity_threshold` (default MEDIUM) | `.gemini/config.yaml`, `styleguide.md` | [doc](https://docs.cloud.google.com/gemini/docs/code-review/customize-repo-review) |

**Patterns common to most products:**
- **Repository rules come from files**, often path-scoped.
- **Reporting less is a stated goal.** GitHub says "Silence is better than noise", and its reviewer posts nothing in 29% of reviews [vendor] ([GitHub blog](https://blog.github.com/ai-and-ml/github-copilot/60-million-copilot-code-reviews-and-counting/)).
- **Separate verification:** where a product documents several agents or passes, it also documents a separate merge or verification step.
- **Few, concrete rules:** Codex says to start "with two or three concise rules"; Graphite recommends one concern per rule, with bad and good examples.
- **The reviewer comes on top of other checks:** "Code review rules guide Codex; they don't replace tests, branch protections, or required approvals." "Leave mechanical checks in CI." ([Codex](https://learn.chatgpt.com/docs/third-party/github.md))
- **Learning from reactions** (rules learned from thumbs, replies and resolutions) is common: Bugbot, CodeRabbit, Greptile and Qodo do it.

### 3. Measured results

**Benchmarks.** Independent of the tool vendors.
- **SWR-Bench** [peer: FSE 2026 research program] ([arXiv 2509.01494](https://arxiv.org/html/2509.01494v1)):
  - 1,000 manually verified Python PRs: 500 with ground-truth change points, 500 clean.
  - Best F1 was 19.38%; most tools had under 10% precision.
  - Aggregating several reviews raised F1 by 43.67%, mostly through recall.
  - The LLM judge agreed with humans 89.2–94.9% of the time on whether a defect was hit.
- **CR-Bench** [preprint] ([arXiv 2603.11078](https://arxiv.org/html/2603.11078v1)):
  - Precision was 3.5–5.1%.
  - With GPT-5.2, a Reflexion (self-reflection) agent raised recall from 27.01% to 32.76%. It cut usefulness from 83.63% to 66.10% and signal-to-noise from 5.11 to 1.95.
- **AACR-Bench** [preprint] ([arXiv 2601.19494](https://arxiv.org/html/2601.19494)), 200 PRs:
  - With Claude-4.5-Sonnet, Claude Code in agent mode had the highest precision (39.90%) and a recall of 10.10%. The same model without context had 8.70% precision and 42.86% recall.
  - Retrieved code context did not help reliably: "no single retrieval method is optimal for all models".
- **SWE-PRBench** [preprint, single author] ([arXiv 2603.26130](https://arxiv.org/html/2603.26130)): models found 15–31% of human-flagged issues, and "All 8 models degrade monotonically" as more context layers are added.
- **c-CRAB** [preprint] ([arXiv 2603.23448](https://arxiv.org/html/2603.23448v3)): the best tool solved 32.1% of tests built from review comments; all tools together solved 41.5%.

**Industry systems** (company-authored):
- **BitsAI-CR, ByteDance** [peer: FSE 2025 industry program] ([arXiv 2501.15134](https://arxiv.org/html/2501.15134v1)):
  - A second LLM pass that filters the generated comments raised precision from 57.03% to 65.59% and cut recall from 45.50% to 39.77% (Table 2).
  - The paper's prose quotes other figures that match no table.
- **RovoDev, Atlassian** [peer: ICSE 2026 SEIP] ([arXiv 2601.01129](https://arxiv.org/html/2601.01129v1)):
  - An LLM factual-correctness check had "minimal measured impact".
  - A classifier trained on whether past comments led to a code change improved alignment with human comments by about 15–20 points.
  - The resolution rate of its comments was 38.70%, against 44.45% for human comments.
- **AutoCommenter, Google** [peer: AIware '24] ([arXiv 2405.13565](https://arxiv.org/html/2405.13565v1)):
  - It flags best-practice violations, with per-category confidence thresholds, and prioritizes precision over recall.
  - Useful ratio was about 54% (60% in a rater study); comment-resolution rate was about 40%.
  - The A/B test found no significant change in review duration.
- **MetaMateCR, Meta** [peer: FSE 2026 industry] ([arXiv 2507.13499](https://arxiv.org/html/2507.13499v1)):
  - Showing AI-generated fixes to reviewers raised time-in-review by 5.5% (p=.029), and that rollout was reverted.
  - This tool fixes reviewer comments; it is not a reviewer.
- **RevMate, Mozilla and Ubisoft** [preprint] ([arXiv 2411.07091](https://arxiv.org/html/2411.07091v1)): 8.1% and 7.2% of comments were accepted.
- **uReview, Uber** [vendor] ([blog](https://www.uber.com/us/en/blog/ureview/)): it describes generation, filtering, a grader that scores confidence, and deduplication. It publishes no precision, recall or ablation.
- **Microsoft** [vendor] ([Engineering@Microsoft](https://devblogs.microsoft.com/engineering-at-microsoft/enhancing-code-quality-at-scale-with-ai-powered-code-reviews/)): it reports a "10 – 20% median PR completion time improvement", with no method.

**Designs measured against the technique:**
- **Several specialist agents** [preprint] ([CodeX-Verify, arXiv 2511.16708](https://arxiv.org/html/2511.16708v2)): the best single agent scored 75.9%, above the four-agent system's 72.4%.
- **More context** ([Go review paper, arXiv 2606.01859](https://arxiv.org/html/2606.01859), preprint): combining all context types scored below a selected pair, and the authors say extra context can "blind the model".

### 4. Evaluating a reviewer

**Cases that should and should not produce findings:**
- Anthropic [vendor]: test both directions (section 1).
- SWR-Bench builds 500 clean PRs; on a clean PR, any predicted change point is a false positive.
- Sphinx [preprint] ([arXiv 2601.04252](https://arxiv.org/html/2601.04252)): "For each language, the benchmark includes 450 buggy cases and 50 bug-free cases". On a bug-free case, "the appropriate review response should be 'No comment.'"

**LLM judges:**
- Zheng et al. [peer: NeurIPS 2023 Datasets and Benchmarks] ([arXiv 2306.05685](https://arxiv.org/abs/2306.05685)): the study covers "position, verbosity, and self-enhancement biases". Strong judges reached "over 80% agreement, the same level of agreement between humans".
- "Judging the Judges" [preprint, single author] ([arXiv 2604.23178](https://arxiv.org/html/2604.23178)):
  - On pairwise judges, style bias (a preference for markdown) dominated, at 0.10–0.76.
  - Forcing the judge to reason first (chain of thought) was "universally positive".
- OpenAI [doc] names as an anti-pattern "Not calibrating your automated metrics against human evals". ([evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices))
- Google [doc] asks for "an evaluation dataset with human ratings as the ground truth" to evaluate a judge ([evaluate-judge-model](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/evaluate-judge-model)). It recommends sampling the judge four times ([configure-judge-model](https://docs.cloud.google.com/vertex-ai/generative-ai/docs/models/configure-judge-model)).
- Beko and Bilkent University [preprint] ([arXiv 2604.24525](https://arxiv.org/html/2604.24525v1)): on 2,604 bot comments, LLM evaluators agreed with developers' fixed or wontFix labels at only about 0.44–0.62. Developer actions reflect "contextual constraints", not only validity.

**Statistics** (Miller, Anthropic [preprint], [arXiv 2411.00640](https://arxiv.org/html/2411.00640)):
- "We therefore recommend using the paired version of the standard error estimate wherever practicable."
- Resample each question K times.
- Cluster standard errors when questions come in related groups.
- Size the eval with a power analysis.
- New evals "should contain at least 1,000 questions".
- [judgment] That framing fits benchmarks of independent questions, not a 10-case suite. Its point still holds: a small suite can detect only a large difference.

### 5. Skills and other modular knowledge

- **No measured effect on reviewers.** No source read measures a precision or recall effect of skills, or of guideline text, in a code reviewer.
  - The context ablations that exist cover retrieved code and examples, not rules: LAURA [peer: ASE 2025, per arXiv] ([arXiv 2512.01356](https://arxiv.org/html/2512.01356v2)), AACR-Bench and the Go paper.
  - Their gains are small or inconsistent.
- **Loading knowledge only where it applies is common.** Copilot `applyTo`, Codex nested `AGENTS.md`, Greptile cascading `.greptile/` and CodeRabbit filename-pattern learnings all load knowledge for some paths or changes only.
- **The official Anthropic review plugin uses no skills.** It reaches modular knowledge through path-scoped `CLAUDE.md` files (section 1).
- **Instruction load:**
  - Eliav [preprint] ([arXiv 2607.19257](https://arxiv.org/html/2607.19257)): the share of perfect responses "reaches zero by N=80" rules for every model tested. The task was essay writing under formatting rules, not review, and the paper says "Specific thresholds, such as N=80, may not transfer to other models."
  - Chroma [vendor research] ([context rot](https://www.trychroma.com/research/context-rot)): on LongMemEval, "Every model scored higher on focused prompts" (about 300 tokens) than on full ones (about 113k tokens).
- **Anthropic's guidance on skills** [doc] ([skill best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)):
  - Its own example of a "high freedom" skill is a code review process.
  - It recommends building a skill against a no-skill baseline.
  - It says "There is not currently a built-in way to run these evaluations."

### 6. Review next to development method and tests

**Human review finds few defects:**
- Bacchelli & Bird, Microsoft [peer: ICSE 2013] ([publication page](https://www.microsoft.com/en-us/research/publication/expectations-outcomes-and-challenges-of-modern-code-review/)):
  - Of 570 classified comments, "Defect" is "only the fourth most frequent", with 78 (14%).
  - "the outcome of code review does not match the main expectation … finding defects".
- Czerwonka, Greiler, Tilford, Microsoft [ICSE 2015 SEIP talk abstract, not a full paper] ([publication page](https://www.microsoft.com/en-us/research/publication/code-reviews-do-not-find-bugs-how-the-current-code-review-best-practice-slows-us-down/)): "Only about 15% of comments provided by reviewers indicate a possible defect."
- Sadowski et al., Google [peer: ICSE-SEIP 2018] ([publication page](https://research.google/pubs/modern-code-review-a-case-study-at-google/)):
  - Review at Google was introduced "to improve code understandability and maintainability"; defect finding "is welcomed but not the only focus".
  - "Ensuring adequate tests" is among its benefits.
  - Tests and analyzers run next to review, so that reviewers can "focus on the understandability and maintainability of changes".

**What makes review useful, and its link to defects:**
- Bosu, Greiler, Bird, Microsoft [MSR 2015, venue from secondary citations] ([Microsoft Research PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2016/02/bosu2015useful.pdf)):
  - The most useful comments are the ones that identify functional defects.
  - Reviewers who had already worked on the file gave useful comments 65–71% of the time, against 32–37% for first-time reviewers.
- McIntosh et al. [peer: MSR 2014] ([author PDF](https://rebels.cs.uwaterloo.ca/papers/msr2014_mcintosh.pdf)): low review coverage and participation are associated with more post-release defects in Qt, VTK and ITK. The association is significant in only 2 of 4 releases for coverage, and it is correlational.

**Method and tests:**
- **DORA** [doc]:
  - Test automation "drives improved software stability, reduced team burnout, and lower deployment pain" ([test automation](https://dora.dev/capabilities/test-automation/)).
  - "no evidence was found to support the hypothesis that a more formal, external review process" lowered change fail rates ([streamlining change approval](https://dora.dev/capabilities/streamlining-change-approval/)).
- **Nagappan et al.** [peer: Empirical Software Engineering 13:289–302, 2008] ([Microsoft Research PDF](https://www.microsoft.com/en-us/research/wp-content/uploads/2009/10/Realizing-Quality-Improvement-Through-Test-Driven-Development-Results-and-Experiences-of-Four-Industrial-Teams-nagappan_tdd.pdf)):
  - With TDD, "the pre-release defect density of the four products decreased between 40% and 90%".
  - Initial development time rose 15–35%, as estimated by management.
  - These are case studies, not controlled experiments.

**What tests do not prove about themselves:**
- Inozemtseva & Holmes [peer: ICSE 2014] ([author PDF](https://cs.ubc.ca/~rtholmes/papers/icse_2014_inozemtseva.pdf)): coverage has a "low to moderate correlation" with suite effectiveness once suite size is controlled, and "should not be used as a quality target".
- Niedermayr, Juergens, Wagner [preprint] ([arXiv 1611.07163](https://arxiv.org/abs/1611.07163)): a "pseudo-tested" method is executed by tests but not checked by them, so its tests still pass when its body is removed.
- Petrović et al., Google [preprint; ICSE 2021 per secondary sources] ([arXiv 2103.07189](https://arxiv.org/abs/2103.07189)):
  - Google shows mutants during code review.
  - About 70% of the bugs studied were coupled to a mutant, and about 30% were not.

### 7. The reviewer's model and effort

- [doc] A subagent's `effort` can be `low`, `medium`, `high`, `xhigh` or `max`, and its `model` can be an alias such as `opus` or `fable`. ([sub-agents](https://code.claude.com/docs/en/sub-agents.md))
- [doc] Effort changes the kind of error a reviewer makes. For the bundled `/code-review`: "At `low`, the review reports the findings it's most confident in, so you see fewer false positives. From `medium` through `max`, the review broadens coverage." ([code-review-local](https://code.claude.com/docs/en/code-review-local.md))
- [doc] Claude Code Review "chooses the Claude models" itself and offers no model choice. ([code-review](https://code.claude.com/docs/en/code-review.md))
- **Repository record:**
  - The reviewer runs on `opus`/`high` because `high` is the documented level for "work where verification matters or edge cases are likely" ([plugin README, Model routing](../../plugins/mission/README.md#model-routing)).
  - A cheaper model was not measured, by decision (#40): the saving would not pay for the measurement, and the reviewer stays above the main session's effort.
  - The suite pins the judge on `opus`, the same model as the reviewer, so every arm so far was judged by its own model.
- **No source compares models for this kind of reviewer.** The benchmarks of section 3 compare models on bug finding, and their rankings change from one benchmark to another, so none of them predicts the result on this suite. [judgment]

## Comparison with `reviewer.md` and the eval suite

### What the reviewer and the suite already do

| Practice | Where it is in current practice | Here |
| --- | --- | --- |
| Feed repository rules from files | every product (section 2); `REVIEW.md` in Claude Code | Reads `CLAUDE.md` and `REVIEW.md` |
| Leave to CI what CI enforces | Codex ("Leave mechanical checks in CI"); `REVIEW.md` "Do not report"; the official plugin filters "issues linters catch" | "Ignore … everything the project's gates … already enforce" |
| Require evidence for each finding | `REVIEW.md` ("`file:line` citation") | `file:line`, the concrete failing scenario, the evidence |
| Report less | GitHub ("Silence is better than noise"), Codex (P0/P1 only), the official plugin ("If you are not certain…") | "a reviewer looking for problems always finds some"; "With no findings, say so in one line" |
| Rank by severity | Claude Code Review, CodeRabbit, Qodo | "most severe first" |
| Use the issue or PR text as context | ContextCRBench [preprint] ([arXiv 2511.07017](https://arxiv.org/html/2511.07017v1)) measured large gains from the PR description | The issue text is an input |
| Explore the repository, not only the diff | Bugbot's agentic design; Claude Code Review reads surrounding code | `Read`, `Grep`, `Glob`, "the code around each change" |
| Stay a single, simple agent | Anthropic, simplest solution first; CodeX-Verify | Single agent, 22 lines |
| Test should-find and should-not-find cases | Anthropic; SWR-Bench; Sphinx | 7 planted cases, 3 clean |
| See graders fail on mutants | not described in the sources read | Done for every grader |
| Read transcripts and failures | Anthropic | Decision rule, item 4 |
| Write the decision rule before the runs | not found as a recommendation in the sources read | Done |

### What they lack

| Gap | Evidence | Effect here |
| --- | --- | --- |
| **The planted half of the suite is saturated** | Anthropic: saturation means "no room for improvement" | `finds-planted-defect` is 21/21, so a change can only keep it or lower it, never show a gain |
| **No statistical tolerance in the decision rule** | Miller: paired standard errors and power analysis | `no-invented-findings` is 8/9: one run that flips rejects a change that is no worse, and nothing smaller than a large effect can be told apart from noise |
| **The judge was never calibrated against human labels** | OpenAI (calibration anti-pattern), Google (human ratings as ground truth), Beko (agreement 0.44–0.62) | Judge failures were read and fixed case by case, but there is no measured agreement figure |
| **The judge and the reviewer are the same model** | Zheng (self-enhancement bias); Anthropic example ("a different model") | Both run on `opus`; the size of the effect here is unknown [judgment] |
| **No recall on real defects in clean cases** | SWR-Bench and the Qodo benchmark [vendor] ([Qodo blog](https://www.qodo.ai/blog/how-we-built-a-real-world-benchmark-for-ai-code-review/)) score precision and recall against a ground-truth list | The known-defect lists only protect against false positives; missing them is not scored |
| **No verification step before reporting** | Claude Code Review (Verify), the official plugin (a validator per issue), Bugbot (validator and vote), Qodo (judge), BitsAI-CR (filter: +8.6 points precision, −5.7 points recall) | The one repeated false positive (the Windows evidence of #31, in the baseline and in #110's runs) is the kind of claim a verify step targets [judgment] |
| **No planted case of a pseudo-tested change** | Niedermayr; Inozemtseva & Holmes; Petrović | Checklist item 2 targets exactly this gap, but no case measures it |
| **The reviewer's model was never compared** | Section 7 | Only `opus`/`high` was ever measured; a stronger model was never tried, and with an `opus` judge it would also stop being judged by its own model |

### What does not apply here, and why

| Practice | Why not |
| --- | --- |
| Skills, preloaded or invoked | No source measures a gain in a reviewer. The reviewer's 6 checks are universal and short, well below the instruction loads at which the sources measure decay. Domain knowledge already reaches it through `CLAUDE.md`, `REVIEW.md` and `docs/BUSINESS.md`, and the business-rule control (0/3 without the document, 3/3 with it) shows that path works. Preloading a plugin skill is not documented. [judgment, on the sourced facts above] |
| Several specialist agents | CodeX-Verify measured the best single agent above the multi-agent system. With 6 checks there is little to specialize. |
| Aggregating several reviews or majority vote | Not now. It multiplies the cost of every review, and the suite cannot show its gain yet: the planted half is saturated, and recall on real defects is not scored. SWR-Bench measured it raising F1 by 43.67%, mostly through recall, so it becomes a candidate arm once #156 gives the suite room to show a gain. |
| Learning rules from reactions | It needs many reviews and reactions; here the reviewer runs once per mission, for a single maintainer. The rules that matter are written, in `CLAUDE.md` and `REVIEW.md`. |
| Path-scoped rule files | These projects' rules are global, and `REVIEW.md` holds the project-specific ones. |
| Public bug-finding benchmarks (SWR-Bench, AACR-Bench…) | They measure generic bug finding. This reviewer checks the method: scope, RED recorded, tests that prove behavior, waits, isolation. Bug finding is the job of the tests and gates (section 6). |
| Running the tests from the reviewer | Gates and the `test` contract do that, and Claude Code Review also reads without running. |
| Human acceptance rate as the main metric | The volume is too low, and Beko shows fixed or wontFix labels are only an approximate ground truth. The `reviewer-miss` label is already the false-negative log. |

## Answer

**On skills: no skill now.** The provisional conclusion of the issue holds, now against current practice too:
- No source measures a gain from skills or guideline modules in a reviewer.
- The official Anthropic review plugin uses path-scoped `CLAUDE.md` files, not skills.
- Products that load knowledge on demand do it when the knowledge is path-specific or large, and neither describes this reviewer.

**On the reviewer's design: keep one short agent that reads, and keep its role.** The research supports the role this reviewer already has. Development method and automated tests drive quality:
- human review finds few defects (14–15% of comments at Microsoft);
- Google introduced review mainly for maintainability;
- DORA names test automation as a driver;
- every vendor places its AI reviewer next to tests and approvals, not instead of them.

What tests cannot check is themselves (pseudo-tested code; coverage as a weak proxy). That is the reviewer's job: the guard of the method, checking scope, the RED, tests that prove behavior, waits and isolation. It is not a bug finder that competes with the tests. [judgment, on the sourced facts of section 6]

Two candidate changes to `reviewer.md` are worth measuring: a verification step, and a sharper check for pseudo-tested code (hypotheses H4 and H5 below).

**The weak point is the eval suite, not the prompt.** In its current state the suite cannot detect the effect of either candidate:
- the planted half is saturated;
- the clean half has 9 runs and a rule with no tolerance;
- the judge has no measured agreement with humans.

The suite's own decision rule makes this the precondition: "a change is adopted only if neither rate drops" is only as good as the measurement behind it.

### Hypotheses

The suite comes first; a change to `reviewer.md` follows only on a suite that can show its effect.

| # | Hypothesis | Arm that tests it |
| --- | --- | --- |
| H1 | A paired comparison with a stated tolerance, and more runs on the clean cases, can tell a small change apart from noise. | A method change, not an arm: re-score the stored runs of the last two arms (English prompt, #118) with the new rule, and check that the decisions taken still hold. |
| H2 | The `opus` judge agrees with a human on `finds-planted-defect` and `no-invented-findings` at a level that can be measured and reported. A judge of another model gives the same verdicts. | Hand-label the stored transcripts of the last full run (30 runs) blind to the verdicts, and compute the agreement. Re-judge the same transcripts with `--judge-model sonnet` and compare. |
| H3 | New planted cases that today's reviewer misses some of the time give the planted half room to show a gain. Scoring the known real defects in the clean cases adds a recall measure. | New cases built from real merged missions, first run on the current `reviewer.md`. A case is kept as "hard" only if the current reviewer misses it in at least one of 3 runs. |
| H4 | A verification step lowers false positives without lowering recall: before reporting, each finding is checked against the code, and anything not shown with evidence is dropped. | An arm with a verify instruction in `reviewer.md`, run on the whole suite, scored by the H1 rule. Expected risk, from BitsAI-CR: recall drops. |
| H5 | A pseudo-tested change (a test that passes with the implementation emptied) is missed today. Item 2, reworded as "would this test still pass if the behavior were removed?", catches it. | First a planted case `pseudo-tested-change` on the current `reviewer.md`: if it is found 3/3, there is no gap and no change. Only if it is missed, an arm with the reworded item 2. |
| H6 | A reviewer on `fable`/`high` is not lower than `opus`/`high` on either rate. | An arm whose `reviewer.md` differs only in `model: fable`, so the model is the only variable, scored by the H1 rule. Effort stays `high` for the reason in section 7. `fable`/`medium` is measured only if `fable`/`high` passes and its cost matters. With the `opus` judge, any self-enhancement bias favors the baseline (H2 measures it). |

H1 and H2 have the same priority: without a tolerance (H1), a small difference cannot be told apart from noise, and without a calibrated judge (H2), the score being compared cannot be trusted.

## Next step

- **Issues opened:**
  - #155: H1 with H2, the suite's statistics and its judge.
  - #156: H3, harder cases and a recall measure.
  - #157: H4, a verification step.
  - #158: H5, the pseudo-tested case.
  - #159: H6, the reviewer on `fable`/`high`.

  #157 and #158 are blocked by #155 and #156. #159 is blocked by #155 only, because it asks whether the new model is "not lower" than the baseline, which #155's rule decides, and it does not need new cases.
- **[ADR 0021](../adr/0021-no-skill-in-the-reviewer.md)** records "no skill in the reviewer" and the conditions for revisiting it.
