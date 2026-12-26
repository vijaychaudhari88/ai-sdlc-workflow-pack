# AI-Driven SDLC Blueprint

This blueprint is the source of truth for stage ownership in `ai-sdlc-workflow-pack`. Every stage has one AI agent owner, a human checkpoint owner, and a governing gate or loop. Optional engineering rigor fits inside these stages; it never adds extra agents or bypasses a gate.

## 1:1 Stage Mapping

| # | Stage | Activities | AI agent owner | Human checkpoint | Governs / output |
|---|---|---|---|---|---|
| 1 | **Plan** | Import issues, sanitize untrusted text, prioritize, score readiness, choose track | `sdlc-triage` | **Product owner** approves scope | Ready ticket (`templates/TICKET.md`), risk track, acceptance criteria |
| 2 | **Design** | Write spec, map dependencies and blast radius, ADR/threat notes, feature list | `sdlc-architect` | **Tech lead** signs off design | Approved `SPEC.md`, `ADR.md`, dependency map, `feature_list.json` |
| 3 | **Build** | Write code, add/update tests, open PR | `sdlc-coding` | PR author cannot approve; PR author ≠ approver | Shared **bounded Auto retry** loop with Test |
| 4 | **Test** | Write and run tests, run CI checks, fix failures | `sdlc-qa` | QA evidence is checked at review | Shared **bounded Auto retry** loop with Build |
| 5 | **Review** | First-pass code review, security scan, Scorecards, test-diff check | `sdlc-review` | **Engineer** approves PR; author ≠ approver | `MERGE_EVIDENCE.md` with Code Verdict + Test-Diff Verdict |
| 6 | **Deploy** | Promote behind flags, monitor rollout, roll back on trigger | `sdlc-release` | **Release manager** approves production release | `RELEASE_PLAN.md`, flag ladder, rollback/halt plan |
| 7 | **Operate** | Monitor SLOs, triage incidents, RCA, drift detection | `sdlc-sre` | **On-call engineer** owns incident | Default Rung 1: read-only RCA; rungs 2–3 are gated |
| ↺ | **Feedback Loop** | Turn SLO breach, incident, drift report, or repeat mistake into a prioritized Plan issue | `sdlc-sre` → `sdlc-triage` | **Product owner** re-prioritizes | Prioritized Plan follow-up, linked incident/drift evidence |

```text
Plan ──► Design ──► Build ◄─► Test ──► Review ──► Deploy ──► Operate
 ▲                  │ Auto retry loop (max 2 CI rounds)          │
 └───────────────────┴──────────── Feedback Loop ◄────────────────┘
```

## Human Checkpoints and Gates

- **Plan:** Product owner approves scope and track before design or coding starts.
- **Design:** Tech lead signs off spec and dependency map; High-Assurance adds threat notes and an ADR.
- **Review:** An engineer who is not the author approves the PR after reading the Merge Evidence Packet. Agents can review first; they cannot approve.
- **Deploy:** Release manager approves production promotion. Flags decouple release from exposure; a documented trigger rolls back automatically.
- **Operate:** On-call engineer owns the incident. SRE autonomy is progressive: **Rung 1** read-only RCA (default in this pack), **Rung 2** gated PR through Coding/Review, **Rung 3** instant-undo actions only, with explicit human approval and zero deploy/observability secrets in agent environments.

## Shared Bounded Auto Retry (Build ↔ Test)

Build and Test share one retry loop, not two competing loops:

1. Agent attempts a fix after a failing CI round and records what failed and what changed.
2. Default ceiling: **2 CI repair rounds**, configurable to 1–2 for stricter or faster tracks.
3. Independent hard caps: model steps/turns and wall-clock/token budget. Hitting either cap stops the loop immediately.
4. On exhaustion, the agent stops, records failure evidence, and escalates to a human. No infinite loop, no silent test weakening, no repeated identical attempt.
5. Test-diff changes are recorded for attestation; deleting, skipping, or weakening tests is forbidden.

## Zero-Context Review Guidance

Run spec critique and PR review in a fresh session with no author context. The reviewer sees the request, approved spec, diff, tests, and evidence packet; it does not see the author's rationale unless written in the packet. A human engineer still owns approval.

## Anti-Collision and Single-Owner Rule

- One stage, one owner agent, one command. Do not add overlapping orchestrator hooks or auto-trigger global competing routers alongside `sdlc-*`.
- The explicit slash command or user invocation selects the stage owner. Commands do not spawn ad-hoc parallel ownership for the same stage.
- Skill names, agent names, and command names use the `sdlc-` prefix to avoid collisions with global names.

## Optional Engineering Rigor Inside the 7 Stages

These practices add depth inside existing stages. They do not create new agents, stages, or approval paths.

| Optional practice | Slot it inside | What it adds | Boundary |
|---|---|---|---|
| **Foundation prep** | Plan (`sdlc-triage`) | Collect constraints, glossary terms, environments, existing contracts, and unknowns before scope approval | Product owner still approves scope; no code changes |
| **Throwaway Spike / Prototype** | Design (`sdlc-architect`) or Build (`sdlc-coding`) | Timeboxed experiment to answer one technical question; written finding feeds spec/ADR | Non-production, no secrets, discarded or rewritten after learning; cannot be merged as production code; timebox stated in spec |
| **Fresh-session Task Decomposition** | Design → Build (`sdlc-architect` → `sdlc-coding`) | Break approved work into context-sized tasks in `feature_list.json` with dependencies and verification commands | Decomposition cannot expand approved scope; each task maps to an acceptance criterion |
| **Threat modeling / security review** | Design and Review | Trust boundaries, abuse cases, permission review, dependency/lockfile diff | High-Assurance requires both; human gates remain |
| **Independent test-diff audit** | Test and Review | Verify tests were added or changed for the right reason and not weakened | Author ≠ approver; recorded in Merge Evidence Packet |

## Artifact Flow

```text
Issue -> TICKET.md -> SPEC.md + ADR.md + feature_list.json
      -> code + tests -> MERGE_EVIDENCE.md
      -> RELEASE_PLAN.md -> deployed change
      -> DRIFT_REPORT.md / POSTMORTEM.md -> Feedback Loop -> new Plan issue
```

## Adaptive Tracks

- **Fast Track:** ≤50 changed lines and low risk. Lightweight ticket, code + tests + fresh-session review, author ≠ approver.
- **Standard Track:** multi-file feature or normal change. Full 7-stage flow with spec/dependency mapping when non-trivial and Merge Evidence Packet.
- **High-Assurance Track:** auth, payments, schema/migrations, regulated or cross-service changes. Full spec + ADR + threat notes, dual verdicts, no auto-merge, mandatory human gates, SRE Rung 1 default.

Tracks may tighten controls; they never disable safety invariants, human ownership, or author ≠ approver.
