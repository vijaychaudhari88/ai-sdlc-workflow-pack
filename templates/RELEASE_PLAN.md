# RELEASE_PLAN: <release / version>

- **Release owner:** `sdlc-release`
- **Human approver:** `<Release manager>`
- **Related tickets / PRs:** `<links>`
- **Risk track:** `<Fast / Standard / High-Assurance>`
- **Target date / window:** `<date + timezone>`

## Scope and Changes

- **Included changes:**
- **Excluded changes (explicitly not in this release):**
- **Schema / migration / config changes:**
- **Dependencies and lockfile updates:**

## Feature Flags and Rollout Ladder

| Rung | Audience / traffic | Flag state | Entry criteria | Observation window | Rollback target |
|---|---|---|---|---|---|
| 0 | Internal / off | `flag=off` | Merged, CI green | | Keep off |
| 1 | Canary / 1–5% | `flag=canary` | Baseline healthy | <duration> | Disable flag |
| 2 | Partial / 25–50% | `flag=partial` | Canary metrics within thresholds | <duration> | Disable flag |
| 3 | Full / 100% | `flag=on` | Partial metrics healthy | <duration> | Disable flag / revert |

> Never promote to the next rung if any canary metric or error budget is breached. High-Assurance releases require explicit human approval at each rung.

## Canary Metrics and Thresholds

| Metric | Baseline | Alert threshold | Abort threshold | Data source |
|---|---|---|---|---|
| Error rate / 5xx | | | | |
| Latency (p95/p99) | | | | |
| Saturation / resource use | | | | |
| Business / conversion KPI | | | | |
| Custom domain signal | | | | |

## Auto-Rollback, Forward-Fix, and Halt Triggers

- **Automatic rollback triggers:** `<metric threshold, duration, consecutive windows>`
- **Rollback mechanism:** `<flag off / revert commit / previous artifact / migration down>`
- **Forward-fix allowed when:** `<conditions + approver>`
- **Store-halt (stop writes / stop deploys) triggers:** `<data corruption, elevated write errors, security signal>`
- **Who can trigger halt/rollback:** `<on-call engineer / release manager>`
- **Post-rollback verification:**

## Comms and Observability

- **Dashboards / alerts active:** `<links>`
- **Stakeholders to notify:** `<channels>`
- **Incident bridge / on-call owner:** `<name/rotation>`

## Verification Before Promotion

- [ ] Merge Evidence Packet(s) complete and approved (author ≠ approver)
- [ ] CI green on release artifact/tag
- [ ] Security scan and dependency review passed or accepted
- [ ] Rollback path tested or verified
- [ ] Feature flag default state confirmed
- [ ] No secrets in change set

## Release Manager Sign-Off

- **Release manager (name):** `<name>`
- **Approval timestamp:** `<ISO-8601>`
- **Production promotion approved:** `<yes/no>`
- **Conditions / notes:**
