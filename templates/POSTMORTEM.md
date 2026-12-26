# POSTMORTEM: <incident id / title>

- **Incident owner (on-call engineer):** `<name>`
- **Author:** `sdlc-sre` (draft) / `<human editor>`
- **Severity / status:** `<SEV level>` / `<draft / reviewed / final>`
- **Incident window:** `<start — end, timezone>`
- **Services / customers affected:** `<scope>`

> Blameless review. Focus on system conditions and guardrails, not individuals. Sanitize logs and remove secrets before attaching.

## Executive Summary

<What happened, who was affected, for how long, and current state.>

## SLO / SLA Impact

| SLI | Target / SLO | Observed during incident | Error budget burned | Customer/user impact |
|---|---|---|---|---|
| Availability | | | | |
| Latency | | | | |
| Correctness / data integrity | | | | |
| Throughput | | | | |

- **Estimated user impact (count/percentage/duration):**
- **Financial / compliance / contractual impact (if any):**

## Timeline

| Time (UTC) | Event / detection / action | Actor / system | Evidence link |
|---|---|---|---|
| <hh:mm> | <trigger, alert, change, mitigation> | | |
| | | | |
| | | | |

## Detection and Response

- **How detected (monitor, alert, customer report):**
- **Time to detect / acknowledge / mitigate / resolve:**
- **What worked well:**
- **Where response struggled:**

## Root Cause and Contributing Factors

- **Trigger:**
- **Root cause (technical and systemic):**
- **Contributing factors (process, config, tests, docs, monitoring):**
- **Why existing guardrails/tests did not catch it:**

## Rung 1 / 2 / 3 Actions

| Rung | SRE autonomy level | Action | Status | Owner | Ticket link |
|---|---|---|---|---|---|
| 1 | Read-only RCA | Reproduce and analyze from logs/metrics without mutation | `<done/pending>` | | |
| 2 | Gated PR | Fix/improve tests, runbooks, code through Coding → Review humans | | | |
| 3 | Instant-undo only | Allowlisted instant-revert/flag-off action with explicit approval | | | |

> The SRE agent defaults to Rung 1. Rung 3 actions require an explicit allowlist and on-call approval; no agent holds standing deploy credentials.

## Regression Test and Feedback Loop Link

- **Regression test(s) added or updated:** `<PR link>` (must fail before fix; no test weakening)
- **Why this test prevents recurrence:**
- **Feedback Loop Plan issue:** `<link to TICKET / Plan issue created via sdlc-triage>`
- **Drift report follow-ups:** `<DRIFT_REPORT link / IDs>`
- **Monitor/alert changes:** `<link>`

## Action Items

| Action | Type (prevent/detect/mitigate/docs) | Owner | Due date | Tracking link |
|---|---|---|---|---|
| <action> | | | | |
| | | | | |

## Approvals

- **On-call engineer review:** `<name, date>`
- **Engineering / Product acceptance:** `<name, date>`
- **Follow-up tickets created and prioritized by Product owner:** `<yes/no>`
