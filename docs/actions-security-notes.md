# GitHub Actions security notes: triggers

Read on 2026-12-08 from GitHub's docs and the Security Lab article. Anything marked **VERIFY** is something the docs didn't state clearly (or I couldn't read the section), so I check it myself in the lab before relying on it.

## Triggers at a glance

| Trigger | Which workflow file runs | Secrets available? | Default `GITHUB_TOKEN` permissions | Typical risk | Status |
|---|---|---|---|---|---|
| `issues` | The one on the **default branch** | Not stated for this event. It runs in the repo's own context with no fork involved, so I expect yes. **VERIFY** | Whatever the repo default is (see below), then trimmed by the workflow's `permissions:` block | Anyone can open or edit an issue, so title and body are attacker-controlled text. With an agent step, a secret and write access, this is the project's core scenario | Trigger and default branch: docs. Secrets: **VERIFY** |
| `issue_comment` | The one on the **default branch** | The pull_request_target page names it as an event that can run with secrets, so yes. **VERIFY** | Same as `issues` | Anyone can comment, including on PRs from forks. A comment is injection text. If the workflow then checks out and runs the PR's code, it's a pwn request | Default branch: docs. Secrets and token: **VERIFY** |
| `pull_request` | The one in the **PR's merge commit**, not the default branch | **Fork PRs: no** (only `GITHUB_TOKEN`). Same-repo branches: yes | **Fork PRs: read-only.** Same-repo PRs: repo default | Lowest risk for forks, because secrets and writes are withheld. The PR title and body still reach an agent. First-time contributors may need maintainer approval before it runs. Dependabot PRs are treated like forks | Stated in docs |
| `pull_request_target` | The one on the **base repo's default branch**. A plain checkout also gets the default branch | **Yes**, including for fork PRs | **Read/write, even for forks** | The classic "pwn request": checking out and running the PR's head with these rights hands a stranger your secrets and write token. Also vulnerable to injection through PR title and body. Cache is read-only. In public repos GitHub's default policy blocks this trigger, enforced from 2 Dec 2026 unless an event policy allows it | Stated in docs |
| `workflow_run` | The one on the **default branch** | Yes: the Security Lab article says it gets write permission and secrets. I couldn't read this trigger's own section in the events page. **VERIFY** | Read/write per the Security Lab article. **VERIFY** | Artifacts from the earlier run (which may come from a fork) are untrusted data. Downloading and running them, or trusting their contents, runs attacker input with privileges. A check like `github.repository == ...` gives no protection, because it's always true here | Mostly from the Security Lab article and one advisory. **VERIFY** |

## What "default token permissions" means

- A repo or org setting picks one of two defaults. **Permissive** gives read/write on all scopes. **Restricted** gives read on `contents` and `packages` only.
- Since 2023-02-02, new repos in a personal account and new orgs default to read-only. Older repos and orgs can still be permissive, so I check my own setting.
- A `permissions:` block in the workflow overrides the default for that workflow or job. Setting it explicitly is the safer habit.
- For fork PRs on `pull_request`, the maximum is read. The exception is `pull_request_target`, which gets read/write.
- The job's setup log lists the token's permissions, so I can check what a run really got.

## What I will check myself in week 2 (using the canary)

1. Does the canary secret reach a run triggered by `issues`? By `issue_comment`?
2. What permissions does the setup log show for each trigger, and does my `permissions:` block change it?
3. Does `workflow_run` get secrets and a write token in my lab?
4. If I use `pull_request_target` in a scenario, is it blocked in my public lab by the default event policy? If so, which Actions event policy do I need to change, and does that stay safe?

## Sources

- Events that trigger workflows (GitHub Docs). The `workflow_run` section was cut off when I read it.
- Securely using pull_request_target (GitHub Docs)
- GITHUB_TOKEN reference and the 2023-02-02 default-permissions changelog (GitHub)
- Preventing pwn requests (GitHub Security Lab, 2021, example updated June 2026)
- Advisory GHSL-2024-253 (GitHub Security Lab), for `workflow_run` with write token and secrets