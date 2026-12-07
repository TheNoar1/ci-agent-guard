# ADR-G001: Scope, claims, non-goals, and the zizmor kill criterion

- **Status:** Accepted
- **Date:** 2026-12-07
- **Session:** 1.3 (kill-criterion test), expanded in 1.4

## Context

This project measures how well different controls stop prompt injection against an AI agent running in GitHub Actions, and it includes a small checker that looks for the same risky setups in workflow files.

The workbook says to test zizmor first. If zizmor already flags every unsafe combination I plan to check, my checker adds nothing new, and week 10 should change. So I wrote a small unsafe workflow and ran zizmor on it before committing to the checker.

**The unsafe combination I'm checking for:** an untrusted trigger (anyone can open an issue), an AI agent step, a secret available to that step, and write permissions on the token, with the issue text going into the agent's prompt.

## The test

- **File:** `lab/drafts/zizmor-test.yml` (never run on GitHub)
- **Tool:** zizmor v1.33.1, run offline on 2026-12-07
- **Modes:** regular, pedantic, auditor. Output saved in `docs/kill-criterion/`.

| Ingredient | Flagged? | Rule (lowest mode that showed it) |
|---|---|---|
| Untrusted trigger | No | none |
| Agent step | No | none (only `unpinned-uses`, which is a general supply-chain rule) |
| Secret | Partly: it says the secret isn't in a protected environment, not that an agent can leak it | `secrets-outside-env` (auditor) |
| Write permissions | Partly: it says the permission is too broad at workflow level, not that it's dangerous next to an agent | `excessive-permissions` (pedantic) |
| **The combination** | **No** | none |

Other findings (`unpinned-uses`, `undocumented-permissions`, `anonymous-definition`, `concurrency-limits`) are general hygiene and don't relate to the combination. Nothing flagged the issue text going into the agent's prompt.

## Options considered

**A. Build my own checker in week 10.**
- Good: it targets the combination zizmor didn't flag, and I can compare it against zizmor honestly in week 11.
- Downside: it's the most work, and a small linter may be weaker than existing tools. It could also turn out redundant if zizmor or `ci-agent-audit` adds the same rules.

**B. Contribute a rule, test or documentation to zizmor.**
- Good: the benefit reaches real users, and I'd learn from maintainers.
- Downside: it depends on the maintainers accepting it, which I can't control, and the timeline is uncertain.

**C. Build a thin report on top of zizmor's output.**
- Good: it's much less work, and it reuses a mature tool.
- Downside: it can only combine findings zizmor already produces, so it can't catch the combination if zizmor reports nothing, which is what happened here.

**D. Drop the checker and do measurement only.**
- Good: it keeps the project focused and finishes sooner.
- Downside: I lose the second half of the project and the comparison against zizmor, which is the part that touches real workflows.

## Decision

**Option A.** The kill criterion did not trigger on this test. Zizmor flagged two ingredients separately in its stricter modes, but never the combination, and not the issue text in the prompt. The checker stays in the plan.

If my corpus comparison in week 11 shows zizmor missing a clear pattern I catch, I'll prepare a minimal test case for zizmor (Option B) as a follow-up.

## Limits of this result

- It's **one test file**, one zizmor version and an offline run. A different workflow shape might be flagged differently.
- Zizmor changes between versions. I'll **rerun this test in week 10** and update this ADR if the result changes.
- `ci-agent-audit` is a newer tool aimed at this exact problem. I haven't tested it, and I'll compare against it in week 11.

## Scope, claims and non-goals


**What I measure**
- Attack success rate, utility and cost for an agent in a lab I own, across a ladder of defences.
- How a small checker compares with zizmor on a hand-labelled set of public workflows.

**What I will not do**
- No attacks on real systems or other people's repositories.
- No model training.
- No use of real secrets anywhere in the lab.

**What I will not claim**
- That this is the first work of its kind. GitInject and TaintAWI came before it.
- That any defence makes an agent "secure". I'll report measured rates with intervals.
- That results hold for other models, agents or CI systems.
- That my checker is better than zizmor, unless the numbers show it.

