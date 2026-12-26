# Architecture

`ai-sdlc-workflow-pack` wraps **verbatim vendored originals** (skills, principles, commands, personas) with a single-owner, gated SDLC process: `AGENTS.md` + 11 OpenCode V2 agents + 23 `/sdlc-*` commands + deterministic scripts + SHA-pinned CI.

## Closed Loop (10 Phases)

```mermaid
flowchart LR
  P0[0 Foundation<br/>sdlc-foundation] --> P1[1 Plan<br/>sdlc-triage<br/>Product owner gate]
  P1 --> P2{2 Spike<br/>optional, disposable}
  P2 --> P3[3 Design<br/>sdlc-architect<br/>Tech lead gate]
  P2 --> P4
  P3 --> P4[4 Decompose<br/>sdlc-planner]
  P4 --> P5[5 Build<br/>sdlc-coding]
  P5 <-->|bounded Auto retry<br/>max 2 CI rounds| P6[6 Test<br/>sdlc-qa]
  P6 --> P7[7 Review<br/>sdlc-review<br/>author != approver]
  P7 --> P8[8 Deploy<br/>sdlc-release<br/>Release manager gate]
  P8 --> P9[9 Operate<br/>sdlc-sre<br/>On-call gate]
  P9 -->|drift / incident / SLO breach| FB[Feedback Loop<br/>sdlc-triage<br/>Product owner re-prioritizes]
  FB --> P1
```

Full stage/gate mapping: [sdlc-blueprint.md](sdlc-blueprint.md).

## Inner Loop vs Outer Loop

| | Inner Loop | Outer Loop (Safe Outputs) |
|---|---|---|
| Scope | One PR: Build ↔ Test repair | Repo-level automation: triage, drift |
| Bounded? | Yes: max **2 CI repair rounds** + step/turn/time/token caps; on exhaustion stop, write evidence, escalate | Deterministic default: job 1 (read-only) produces a **schema-validated JSON artifact**; job 2 (write token) reads only that artifact |
| Who writes | `sdlc-coding` / `sdlc-qa` with `mode: all` deny-first permissions | `issues: write` only, never combined with untrusted input execution (Rule of Two) |
| CI files | `validate-pack.yml`, `pr-guardrails.yml`, `base-branch-verify.yml` | `safe-triage.yml`, `drift-report.yml` |

## Layer Cake

```text
AGENTS.md (operating contract: routing table, tracks, invariants)
├── 11 .opencode/agents/sdlc-*.md   — V2 permissions arrays (deny-all first)
├── 23 .opencode/commands/sdlc*.md  — frontmatter: description + agent only, $ARGUMENTS as prompt text
├── 10 .opencode/commands/addyosmani/*.md — verbatim upstream commands (reference-only where skills missing)
├── 89 + 24 .agents/skills/*        — 113 verbatim skills incl. 24 principle-* (byte-checked vs VENDOR_MANIFEST.json)
├── 8 .agents/rules/*.md            — verbatim standalone principles
└── vendor/, VENDOR_MANIFEST.json   — provenance (source repos, 40-char SHAs, SHA-256 digests)
```

- **One phase, one owner agent, one command.** `/sdlc` auto-router classifies Fast / Standard / High-Assurance and hands off to exactly one owner.
- **Vendored originals are immutable.** `scripts/verify_vendor_integrity.py` fails CI on any byte drift across the 196 manifested destination paths.
- **Deterministic guards** live in `scripts/` and run locally (`./scripts/local-ci.sh`) and in `validate-pack.yml` — same commands, zero secrets, no global installs.
