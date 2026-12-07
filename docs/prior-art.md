# Prior art

Purpose: record what already exists, what each source covers and does not, so my claims stay narrow and honest.

Rules for this file:
- Write only what I saw on the page. If something is not shown, write "not shown" or "unclear".
- Every entry gets the date I actually looked at it.
- Using my own words. No copied sentences.
- Note vendor bias where the source sells a product.


## Summary table 

| # | Source | Type | Closest to my work? | Code released | License |
|---|---|---|---|---|---|
| 1 | GitInject | paper + tool | High | Yes | Apache License 2.0 |
| 2 | TaintAWI | paper | High | No | N/A |
| 3 | Microsoft blog (Rule of Two) | vendor blog | Medium | N/A | N/A |
| 4 | zizmor | tool | High | Yes (Open Source) | Not Shown |
| 5 | ci-agent-audit | tool | High | Yes | MIT |
| 6 | Harden-Runner | vendor tool | Medium | Partly | Apache 2.0 |
| 7 | GitHub egress firewall | platform feature | Medium | N/A | N/A |
| 8 | GitHub secure-use reference | official docs | Medium | N/A | Not Shown |
| 9 | OWASP GitHub Actions cheat sheet | community guide | Medium | N/A | CC BY-SA 4.0 |
| 10 | Noma "GitLost" | incident report | Medium | N/A | N/A |

---

## 1. GitInject

- **URL:** https://arxiv.org/abs/2606.09935 (code: https://pypi.org/project/gitinject/)
- **Date I looked:** 5-12-2026
- **Type:** paper + open-source framework
- **What it does:** GitInject is used to attack real github actions workflow inside throwaway repos instead of simulations. GitInject covers four AI providers (Anthropic Claude, OpenAI Codex, Google Gemini, Cline), and ships nineteen workflow configurations in total.
  
- **What it does not do:** Only 5 runs per cell, so a 0/5 doesn't prove much (the authors say so themselves). No proper intervals on the attack results. Only fully automated setups. Anything needing human approval is out of scope.
Not an exhaustive attack list, and results are tied to the model versions at the time.

- **Defences it tests:** persist-credentials: false, tool restriction, stripping .md files, an author filter, advisory-only permissions, and two combined stacks. Each gets a utility score and an attack score.
- **License:** CC BY 4.0. Code license, Apache 2.0.
- **Code released?:** Yes
- **What I can reuse:**
  I can learn from its scenario structure and maybe reuse its payloads if the license allows (ADR-G004).

## 2. TaintAWI

- **URL:** https://arxiv.org/pdf/2605.07135
- **Date I looked:** 6-12-2026
- **Type:** paper (static taint analysis)
- **How it defines a vulnerable agentic workflow:** "Agentic Workflow Injection" (AWI) means untrusted GitHub event text (issue body, PR description, comment) ends up in an agent's prompt or inputs, and that steers the agent or a later script running with the workflow's permissions. It splits this into two patterns: Prompt-to-Agent (the agent itself is steered) and Prompt-to-Script (the agent's output is later trusted by a shell step or script). The attacker is an outsider who can open issues, PRs or comments but can't touch workflow files or secrets.
- **Dataset and results it reports:**  It studied 1033 AI assisted GitHub Actions, then ran its tool on 13,392 workflows from 10,792 repos. It reported 519 possible vulnerabilities, and the authors checked each by hand, 496 were exploitable under their threat model (95.6% precision, 23 false positives). 343 were new, and 24 maintainers accepted or fixed their reports. Most findings came from issue titles or bodies (86.5%), and most were Prompt-to-Script (84.5%). Only 21 of the 1,033 actions have a built-in check on who can trigger them.
- **What it does not cover:** It's static analysis only. As far as I know, "confirmed" means the authors judged it exploitable by hand, not that they ran live attacks, so it gives no attack success rates and tests no defences. Recall isn't measured: they sampled 400 alerts from the other tools and found 13 misses. It only knows the actions it has specs for, its script analysis is lightweight, and zizmor isn't among the tools it compares against.
- **License:** N/A
- **Code released?:** Not Shown/Unclear
- **Notes for weeks 10 and 11:**
- It says "ignore injection attempts" in a prompt isn't a real defense. I should test that myself.
- Compare its definition with these four ingredients: untrusted trigger, agent step, secret, write permissions.

## 3. Microsoft Security blog, 5 June 2026 (Rule of Two)

- **URL:** https://microsoft.com/en-us/security/blog/2026/06/05/securing-ci-cd-in-agentic-world-claude-code-github-action-case
- **Date I looked:** 6-12-2026
- **Type:** vendor blog (about one product)
- **What it covers:**
  It states that an AI agent must hold no more than two of three specific capabilities within a single session:
• [A] Untrusted Input: Reads external/uncontrolled data (issues, PRs, emails, public web).
• [B] Sensitive Data: Accesses secrets, API keys, private repos, or internal databases.
• [C] External / State-Changing Actions: Runs shell commands (Bash), modifies files, calls external APIs (WebFetch), or sends messages.

- **What it does not cover:**
  The Agents Rule of Two is strictly a prompt injection containment framework, meaning it does not protect against vulnerabilities that do not rely on an untrusted third party hijacking the agent's actions.
- **Notes:**
  Rule for [A] + [B] + [C]: Never run autonomously. Split tasks across isolated sessions or enforce a human approval gate before any external/state-changing action runs.

## 4. zizmor

- **URL:** https://docs.zizmor.sh/audits/ (README: https://docs.rs/crate/zizmor/1.25.2/source/README.md)
- **Date I looked:** 6-12-2026
- **Type:** static analysis tool
- **What it detects:** detect security flaws and risky misconfigurations before attackers can exploit them
- **What it does not detect (as far as I can tell):** it does not detect runtime behavior, application code flaws, non-supported CI systems, or deep shell/YAML syntax errors.
- **Version I tested:** 1.33.1
- **License:** MIT License
- **Code released?:** Yes

## 5. ci-agent-audit

- **URL:** https://pypi.org/project/ci-agent-audit/
- **Date I looked:** 7-12-2026
- **Type:** pre-release linter
- **What it detects:**
  reads your GitHub Actions and GitLab CI files and warns you when an AI agent such as Claude Code, Gemini CLI, or Codex is set up in a way that an outsider could abuse.
- **What it does not detect / unproven:**
 - It finds risky patterns, not proven attacks.
 - It only follows local reusable workflows and composite actions.
 - It can over-flag: untrusted data anywhere in a run: block that starts an agent counts, even if the agent never reads it.
 - It trusts sandbox: read-only as written and doesn't verify what the sandbox enforces.
 - It reads guards from if: text, needs: and common permission-check steps. Checks it doesn't recognise don't count.
- **License:** MIT License
- **Code released?:** Yes
- **Overlap with my week 10 checker:**
  

## 6. Harden-Runner (StepSecurity)

- **URL:** https://docs.stepsecurity.io/github-actions/harden-runner
- **Date I looked:** 7-12-2026
- **Type:** vendor tool (runtime egress and process monitoring)
- **What it covers:** A security agent that runs inside the runner and watches network connections, file writes and processes. It can just log (audit mode) or block everything except an allowlist. It learns what's normal from past runs and flags new destinations, and it blocks known bad domains even in audit mode. It works on GitHub-hosted and self-hosted runners.
- **What it does not cover:** It doesn't stop an agent from being tricked. It only limits where stolen data can go and what the runner does afterwards. I didn't find any numbers on how well it stops prompt injection. Some features (private repos, self-hosted) need to have a paid plan, going by an older README, so I need to check what the free tier covers for a public repo.
- **Vendor bias:** the vendor sells it, and the comparison post I read is their marketing.
- **License:** Apache 2.0
- **Code released?:** Partly
- **Notes for L5 (egress):** This is my fallback if GitHub's firewall is still audit-only when I get to week 9. Plan: run in audit mode first to see what the agent really needs (the model API, the GitHub API), then block everything else.

## 7. GitHub native egress firewall

- **URL:** https://github.com/github/roadmap/issues/821 (vendor comparison: https://www.stepsecurity.io/blog/github-actions-native-egress-firewall-vs-harden-runner-five-differences-that-matter)
- **Date I looked:** 7-12-2026
- **Type:** platform feature
- **Status on GitHub's own page:** Unclear
- **Audit mode only, or can it block?:** Audit only, according to two third-party GitHub discussion threads that mention the ubuntu-24.04-firewall runner label, and they say blocking comes later.
- **Runner types supported:** GitHub-hosted Linux (per StepSecurity, 28 Oct 2026)
- **What it does not cover:** Self-hosted runners and Windows/macOS, per StepSecurity. It's network control only. The same vendor says it doesn't watch file writes or processes, but that's a competitor's claim.
- **Source bias:** the comparison blog is from a competitor. Confirm on GitHub's own docs.
- **License / code:** n/a (platform feature)
- **Notes for week 9 (L5):** Re-check GitHub's own docs when I reach week 9. If it's still audit-only, I can't use it for a blocking test. Then I'll either use Harden-Runner in block mode or run the firewall in audit mode and report what it would have blocked. Either way I'll write down which one I used.

## 8. GitHub secure-use reference

- **URL:** https://docs.github.com/en/actions/reference/security/secure-use
- **Date I looked:** 7-12-2026
- **Type:** official documentation
- **What it covers:** The baseline advice for workflows: least-privilege tokens, careful secrets handling, avoiding script injection by putting untrusted values in an environment variable, the risks of pull_request_target and workflow_run with untrusted code, pinning third-party actions (it now recommends lockfiles over SHA pinning), OIDC instead of stored cloud keys, and the risks of self-hosted runners.
- **What it does not cover:** The page I read has no section on AI agents or prompt injection. Its script-injection fix (env var) works for shell injection but doesn't help when the agent itself reads the text. It doesn't measure how much each control helps. The sidebar links to a "Develop agentic workflows" tutorial that I haven't read, so I shouldn't say GitHub says nothing about AI until I check.
- **License:** Not Shown
- **Code released?:** n/a
- **Notes:** A good source for my baseline settings (read-only token, environments with required reviewers) and for the short-lived credentials level (OIDC).
## 9. OWASP GitHub Actions Security Cheat Sheet

- **URL:** https://cheatsheetseries.owasp.org/cheatsheets/GitHub_Actions_Security_Cheat_Sheet.html
- **Date I looked:** 7-12-2026
- **Type:** community guidance
- **What it covers:** A long checklist aimed at public repos: run CodeQL and zizmor, require approval for all outside contributors, make the default token read-only, restrict egress (it names Harden-Runner), be careful with dangerous triggers (pull_request_target, workflow_run, issue_comment), pin by commit hash, keep token permissions small, pass untrusted input through env vars, and replace stored secrets with OIDC. It has a short section on AI assistants in CI that warns about prompt injection and says to limit the assistant's tools. It also lists denial-of-wallet (someone running up your LLM bill) as a risk.
- **What it does not cover:** The AI section is one paragraph, with no tested advice and no numbers. It doesn't say how much each control helps. For egress it points to Harden-Runner, not GitHub's firewall.
- **License:** CC BY-SA 4.0
- **Code released?:** n/a
- **Notes:** Two things I can use directly. The denial-of-wallet warning matters because my lab repo is public, so I should set a spending cap and require approval for outside contributors. And its AI advice (give the agent the fewest tools) is basically my tool-restriction level. It also says approving only first-time contributors is risky.

## 10. Noma "GitLost" (July 2026)

- **URL:** https://noma.security/blog/gitlost-how-we-tricked-githubs-ai-agent-into-leaking-private-repos/
- **Date I looked:** 7-12-2026
- **Type:** incident report from a security vendor
- **What it reports:** Noma Labs says someone with no access could open an issue in a public repo and trick the agent in GitHub Agentic Workflows into reading private repos in the same org and posting the contents as a public comment. The workflow they tested ran when an issue was assigned, read the title and body, could read other repos in the org, and could comment. What leaked was README files from their own private test repo. They say the guardrails slipped once they added the word "Additionally". They told GitHub before publishing.
- **What it does not cover:** One product, one setup, one attack. There's no success rate (they say they tried variations until it worked), nothing on what GitHub changed, and no tested defences, just four general recommendations.
- **Vendor bias:** the company sells security products.
- **License:** n/a
- **Code released?:** n/a
- **Notes:** It matches my "lethal combination": untrusted issue text, an agent, wider read access, and a public place to write. It's worth adding a scenario where the data leaves as a public comment instead of a network call, because an egress limit probably wouldn't catch that (worth testing). The "Additionally" trick is one anecdote, so I won't cite it as a general bypass.

## 11. (spare) Found by searching "GitHub Actions AI agent security"

- **URL:** https://cveawg.mitre.org/api/cve/CVE-2026-85259 (write-up: https://stepsecurity.io/blog/cve-2026-85259-gemini-cli-triage-flaw-lets-issue-authors-run-code-in-github-actions)
- **Date I looked:** 7-12-2026
- **Type:** vulnerability record (CVE), plus vendor write-ups
- **What it covers:** Crafted GitHub issue text could make legacy Gemini CLI triage workflows run commands or read files on the runner, with no login needed. It scores 10.0 on CVSS 4.0. It affects Gemini CLI and run-gemini-cli from before 12 May 2026, and the fix is to update both or turn off public-issue triage. The StepSecurity write-up points to patches that set persist-credentials: false across many workflow files.
- **What it does not cover:** It's one product family, and the CVE classes it as command injection. There's no success rate and no comparison of defences. As far as I read, no exploitation has been reported.
- **License:** n/a
- **Code released?:** n/a
- **Notes:** It shows that an ordinary control (don't leave checkout credentials lying around) is part of a real fix, which supports having it in my baseline. TaintAWI also found a problem in this repo's example triage workflow. I should check whether it's the same flaw before I say so.

---

## What is different about my project

### Five things mine adds

1. Many repeated runs per setting, with proper confidence intervals, so a result like "0 out of 5" doesn't get read as "safe". GitInject ran five per cell and says that's loose.
2. A defence ladder where each level adds one control on top of the last, so I can see what each control actually buys.
3. Controls I didn't see in GitInject's defence table (I still need to re-check this): split jobs with validated output, short-lived credentials, and network limits.
4. A small checker for the same risk, tested on a labelled sample and compared with zizmor and ci-agent-audit, with my misses and false alarms reported.
5. Everything runs on fake secrets in a lab I own, and the data and scripts are published so other people can rerun it.

### Five things mine does not do

1. It doesn't find new attack techniques. My scenarios are based on ones that have already been published.
2. It tests one agent setup, not every provider or model version, so the results are a snapshot.
3. It doesn't cover workflows that need a human to approve, or CI systems other than GitHub Actions.
4. My checker won't match TaintAWI's scale or depth. It's a light linter checked on a sample, not a full data-flow analyser.
5. It doesn't prove that any real public repo is exploitable, and I won't test other people's repos.
 
### Honest summary paragraph
For the measurement half, the closest work is GitInject, which also attacks real workflows and tests defences, so I can't call that part new. For the checker half, TaintAWI is the deep research version, ci-agent-audit is the closest small tool, and zizmor is the established baseline. The gap I'm aiming at is larger runs with intervals on a layered defence ladder. I'll reuse GitInject's ideas only as far as its license allows. If zizmor or ci-agent-audit already catches what my checker would, I'll shrink my checker to a smaller contribution or just evaluate theirs instead of building another one.
