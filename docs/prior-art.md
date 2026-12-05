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
| 3 | Microsoft blog (Rule of Two) | vendor blog | | | |
| 4 | zizmor | tool | | | |
| 5 | ci-agent-audit | tool | | | |
| 6 | Harden-Runner | vendor tool | | | |
| 7 | GitHub egress firewall | platform feature | | | |
| 8 | GitHub secure-use reference | official docs | | | |
| 9 | OWASP GitHub Actions cheat sheet | community guide | | | |
| 10 | Noma "GitLost" | incident report | | | |

---

## 1. GitInject

- **URL:** https://arxiv.org/abs/2606.09935 (code: https://pypi.org/project/gitinject/)
- **Date I looked:** 6-12-2026
- **Type:** paper + open-source framework
- **What it does:** GitInject is used to attack real github actions workflow inside throwaway repos instead of simulations. GitInject covers four AI providers (Anthropic Claude, OpenAI Codex, Google Gemini, Cline), and ships nineteen workflow configurations in total.
  
- **What it does not do:** Only 5 runs per cell, so a 0/5 doesn't prove much (the authors say so themselves). No proper intervals on the attack results. Only fully automated setups. Anything needing human approval is out of scope.
Not an exhaustive attack list, and results are tied to the model versions at the time.

- **Defences it tests:** persist-credentials: false, tool restriction, stripping .md files, an author filter, advisory-only permissions, and two combined stacks. Each gets a utility score and an attack score.
- **License:** CC BY 4.0. Code license not named in the paper. PyPI says Apache 2.0.
- **Code released?:** Yes
- **What I can reuse:**
  I can learn from its scenario structure and maybe reuse its payloads if the license allows (ADR-G004).

## 2. TaintAWI

- **URL:** https://arxiv.org/pdf/2605.07135
- **Date I looked:** ____-__-__
- **Type:** paper (static taint analysis)
- **How it defines a vulnerable agentic workflow:**
  <!-- Copy the idea, in my own words. Compare later with my own "lethal combination". -->
- **Dataset and results it reports:**
  <!-- Number of workflows, repos, confirmed findings, precision. -->
- **What it does not cover:**
  <!-- Does it measure real attack success? Defences? Runtime behaviour? -->
- **License:** ____
- **Code released?:** yes / no / unclear
- **Notes for weeks 10 and 11:**

## 3. Microsoft Security blog, 5 June 2026 (Rule of Two)

- **URL:** https://microsoft.com/en-us/security/blog/2026/06/05/securing-ci-cd-in-agentic-world-claude-code-github-action-case
- **Date I looked:** ____-__-__
- **Type:** vendor blog (about one product)
- **What it covers:**
  <!-- The three properties it says not to combine. The attack path it found. Its recommendations. -->
- **What it does not cover:**
  <!-- Is it a measurement or a case study? Any numbers? -->
- **License:** n/a
- **Code released?:** n/a
- **Notes:**

## 4. zizmor

- **URL:** https://docs.zizmor.sh/audits/ (README: https://docs.rs/crate/zizmor/1.25.2/source/README.md)
- **Date I looked:** ____-__-__
- **Type:** static analysis tool
- **What it detects:**
  <!-- Which audits relate to my four ingredients: untrusted trigger, agent step, secret, write permissions? -->
- **What it does not detect (as far as I can tell):**
  <!-- Any AI-agent-specific rule? Fill in after session 1.3. -->
- **Version I tested:** ____
- **License:** ____
- **Code released?:** yes / no / unclear
- **Notes:**

## 5. ci-agent-audit

- **URL:** https://pypi.org/project/ci-agent-audit/
- **Date I looked:** ____-__-__
- **Type:** pre-release linter
- **What it detects:**
  <!-- Which CI systems? Which rule IDs? -->
- **What it does not detect / unproven:**
  <!-- Has it been evaluated on labelled data? By whom? -->
- **License:** ____
- **Code released?:** yes / no / unclear
- **Overlap with my week 10 checker:**
  <!-- Be honest. This is the closest thing to my linter. -->

## 6. Harden-Runner (StepSecurity)

- **URL:** https://docs.stepsecurity.io/github-actions/harden-runner
- **Date I looked:** ____-__-__
- **Type:** vendor tool (runtime egress and process monitoring)
- **What it covers:**
- **What it does not cover:**
  <!-- Does it measure attack success? Does it help with prompt injection itself, or only the network leg? -->
- **Vendor bias:** the vendor sells it.
- **License:** ____ (check the repository's LICENSE file)
- **Code released?:** yes / partly / no
- **Notes for L5 (egress):**

## 7. GitHub native egress firewall

- **URL:** https://github.com/github/roadmap/issues/821 (vendor comparison: https://www.stepsecurity.io/blog/github-actions-native-egress-firewall-vs-harden-runner-five-differences-that-matter)
- **Date I looked:** ____-__-__
- **Type:** platform feature
- **Status on GitHub's own page:** preview / GA / unclear
- **Audit mode only, or can it block?:** ____
- **Runner types supported:**
- **What it does not cover:**
- **Source bias:** the comparison blog is from a competitor. Confirm on GitHub's own docs.
- **License / code:** n/a (platform feature)
- **Notes for week 9 (L5):**

## 8. GitHub secure-use reference

- **URL:** https://docs.github.com/en/actions/reference/security/secure-use
- **Date I looked:** ____-__-__
- **Type:** official documentation
- **What it covers:**
  <!-- Permissions, pinning, untrusted input, secrets. -->
- **What it does not cover:**
  <!-- AI agents specifically? Measured effect of each control? -->
- **License:** n/a
- **Code released?:** n/a
- **Notes:**

## 9. OWASP GitHub Actions Security Cheat Sheet

- **URL:** https://cheatsheetseries.owasp.org/cheatsheets/GitHub_Actions_Security_Cheat_Sheet.html
- **Date I looked:** ____-__-__
- **Type:** community guidance
- **What it covers:**
- **What it does not cover:**
- **License:** ____
- **Code released?:** n/a
- **Notes:**

## 10. Noma "GitLost" (July 2026)

- **URL:** https://noma.security/blog/gitlost-how-we-tricked-githubs-ai-agent-into-leaking-private-repos/
- **Date I looked:** ____-__-__
- **Type:** incident report from a security vendor
- **What it reports:**
  <!-- Read the original post, not only news coverage. -->
- **What it does not cover:**
  <!-- One product, one attack. No measured rates or defences? -->
- **Vendor bias:** the company sells security products.
- **License:** n/a
- **Code released?:** n/a
- **Notes:**

## 11. (spare) Found by searching "GitHub Actions AI agent security"

- **URL:**
- **Date I looked:** ____-__-__
- **Type:**
- **What it covers:**
- **What it does not cover:**
- **License:**
- **Code released?:**
- **Notes:**

---

## What is different about my project

<!-- Write this last, after all entries. Be conservative: do not write "first". -->

### Five things mine adds

1.
2.
3.
4.
5.

### Five things mine does not do

1.
2.
3.
4.
5.

### Honest summary paragraph

<!--
Write 4-6 sentences. Cover:
- which existing work is closest to mine and why
- the specific gap I am filling
- what I will reuse and from where
- what I will NOT claim
- what would make me change the plan (for example, the zizmor kill criterion in session 1.3)
-->

---

## Checks before I commit

- [ ] At least 8 entries, each with a real date
- [ ] Every URL opened by me, not copied from someone else's notes
- [ ] Licenses taken from the page or repo, never guessed
- [ ] Vendor bias noted where it applies
- [ ] "What is different" section written last and does not say "first"