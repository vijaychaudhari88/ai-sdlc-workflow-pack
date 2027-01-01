# Command Reference — Complete Slash-Command & Decision Matrix

25 canonical `/sdlc*` commands + **56 numbered `/sdlc-<phase>[-<step>]` aliases** (`81` total exported on OpenCode in `full` view; `63` router+alias `SKILL.md` on skill harnesses; `4` in `slim` unless `--aliases-in-slim`) and 10 vendored `/addyosmani/*` commands.

## 1. Custom `/sdlc*` Commands (25)

| Command | Agent | Track(s) | When to Use | When to Skip | Key Original Skills | Human Gate / Fresh Session |
|---|---|---|---|---|---|---|
| `/sdlc` | `sdlc-router` | All | Start any request; auto-select `fast`/`full` via `sdlc-auto-route` | When you already know the exact phase command | `karpathy-guidelines`, `poteto-help` | Hands off to one owner |
| `/sdlc-fast` | `sdlc-router` | Fast | Explicit `fast` profile (`profiles/workflows/fast.json`): Phases 1,5,6,7,8 | High-risk / multi-file (use `/sdlc-full`) | `egm-lite`, `verification-before-completion` | Non-interference: no upgrade |
| `/sdlc-full` | `sdlc-router` | All | Explicit `full` profile (`profiles/workflows/full.json`): Phases 0–9 | ≤50-line low-risk fix | `triage`, `grill-with-docs`, `writing-plans` | Non-interference: no downgrade |
| `/sdlc-help` | `sdlc-router` | All | List commands, tracks, gates | In scripts/CI | — | None |
| `/sdlc-standard` | `sdlc-router` | Standard | Multi-file feature, normal change | Auth/payments/schema | — | Phases 1→8 |
| `/sdlc-high-assurance` | `sdlc-router` | High-Assurance | Auth, payments, schema, regulated, cross-service | Trivial changes | `arena`, `interrogate`, `blast-radius`, `statechart` | Zero auto-approval; dual verdicts |
| `/sdlc-foundation` | `sdlc-foundation` | All (first run) | Establish context, constraints, conventions in a new repo | Repo already bootstrapped | `egm-bootstrap`, `constraint-driven-development`, `no-prose` | Constraints confirmed |
| `/sdlc-plan` | `sdlc-triage` | All | Import issue, sanitize text, score readiness, choose track | Mid-build scope churn (use `/sdlc-feedback`) | `triage`, `grill-me`, `wayfinder`, `research`, `to-questionnaire` | **Product owner** |
| `/sdlc-feedback` | `sdlc-triage` | Standard+ | Turn drift/incident/repeat mistake into Plan issues | Greenfield work with no telemetry | `egm-drift-report`, `correct`, `retro`, `improve-codebase-architecture` | **Product owner** re-prioritizes |
| `/sdlc-spike` | `sdlc-spike` | All | Risky unknown → throwaway prototype on `spike/*` | Known solution exists | `prototype`, `grill-me` | Timeboxed; never merged |
| `/sdlc-design` | `sdlc-architect` | Standard+ | Spec, dependency map, blast radius, ADR | Fast Track | `grill-with-docs`, `domain-modeling`, `egm-draft`, `architect`, `arena` | **Tech lead** |
| `/sdlc-design-review` | `sdlc-architect` | Standard+ | Zero-context critique of the design | Fast Track; same-session review | `egm-review`, `egm-resolve`, `arena` | **Fresh isolated session** |
| `/sdlc-statechart` | `sdlc-architect` | High-Assurance | Model states/transitions; prove invariants | Stateless CRUD | `statechart` | **Tech lead** |
| `/sdlc-decompose` | `sdlc-planner` | Standard+ | Context-sized task list mapped to acceptance criteria | Fast Track (goes straight to build) | `writing-plans`, `to-tickets`, `handoff` | Task list reviewed at Design gate |
| `/sdlc-build` | `sdlc-coding` | All | Implement with TDD in worktree; bounded Auto retry | Docs-only changes | `using-git-worktrees`, `test-driven-development`, `executing-plans`, `systematic-debugging`, `verification-before-completion` | Bounded Auto retry ≤2 CI rounds |
| `/sdlc-test` | `sdlc-qa` | All | Write/run tests, repair CI, attest test diff | CI already green and untouched | `verification-before-completion`, `benchmark-checklist` | Bounded Auto retry ≤2 CI rounds |
| `/sdlc-verify-create` | `sdlc-qa` | Standard+ | Create `verify-<app>` skill at a feature checkpoint | One-liners/typos | `create-verification-skill` | None (proof artifact) |
| `/sdlc-verify-maintain` | `sdlc-qa` | Standard+ | Re-sync `verify-<app>` after `covered_paths` change (`check_verify_drift.py` FAIL) | Drift check green | `maintain-verification-skill` | None |
| `/sdlc-formal-create` | `sdlc-qa` | High-Assurance | Executable formal contract for stateful/safety logic | CRUD | `create-formal-verification-skill` | **Tech lead** at Design |
| `/sdlc-formal-maintain` | `sdlc-qa` | High-Assurance | Update formal contract after state-machine change | Contract unchanged | `maintain-formal-verification-skill` | **Tech lead** |
| `/sdlc-review` | `sdlc-review` | All | First-pass review + Merge Evidence Packet | Author reviewing own work | `requesting-code-review`, `receiving-code-review`, `interrogate`, `show-me-your-work`, `unslop` | **Engineer**; **fresh session**; author ≠ approver |
| `/sdlc-blast-radius` | `sdlc-review` | High-Assurance | What else breaks if this change is wrong | Tiny isolated diffs | `blast-radius`, `interrogate` | **Engineer** |
| `/sdlc-deploy` | `sdlc-release` | All | Flag ladder, rollout, rollback/halt plan | Nothing to ship | `shipping-and-launch`, `ci-cd-and-automation`, `deprecation-and-migration` | **Release manager** |
| `/sdlc-operate` | `sdlc-sre` | All | Rung 1 read-only RCA, SLO/drift watch | No production surface | `observability-and-instrumentation`, `why`, `egm-drift-report` | **On-call engineer** |
| `/sdlc-tutor` | `sdlc-router` | All | Explain stage, why it exists, exact next command, fresh-session needs | When you need file edits (use the phase command) | `karpathy-guidelines`, `principle-*` | Never edits files |

## 1b. Numbered Alias Commands (56 — Canonical Source: `aliases/manifest.json`)

- **Phases 0–3b (21):** `/sdlc-0`, `/sdlc-0-1`, `/sdlc-0-2`, `/sdlc-0-3`, `/sdlc-0-4`, `/sdlc-1`, `/sdlc-1-1`, `/sdlc-1-2`, `/sdlc-1-3`, `/sdlc-1-4`, `/sdlc-2`, `/sdlc-3`, `/sdlc-3-1`, `/sdlc-3-2`, `/sdlc-3-3`, `/sdlc-3-4`, `/sdlc-3b`, `/sdlc-3b-1`, `/sdlc-3b-2`, `/sdlc-3b-3`, `/sdlc-3b-4`
- **Phases 4–6e (19):** `/sdlc-4`, `/sdlc-4-1`, `/sdlc-4-2`, `/sdlc-4-3`, `/sdlc-5`, `/sdlc-5-1`, `/sdlc-5-2`, `/sdlc-5-3`, `/sdlc-5-4`, `/sdlc-5-5`, `/sdlc-5-6`, `/sdlc-6`, `/sdlc-6-1`, `/sdlc-6-2`, `/sdlc-6-3`, `/sdlc-6b`, `/sdlc-6c`, `/sdlc-6d`, `/sdlc-6e`
- **Phases 7–9 & Feedback (16):** `/sdlc-7`, `/sdlc-7-1`, `/sdlc-7-2`, `/sdlc-7-3`, `/sdlc-7b`, `/sdlc-8`, `/sdlc-8-1`, `/sdlc-8-2`, `/sdlc-8-3`, `/sdlc-9`, `/sdlc-9-1`, `/sdlc-9-2`, `/sdlc-fb`, `/sdlc-fb-1`, `/sdlc-fb-2`, `/sdlc-fb-3`

Codex invokes `$sdlc-<id>`, Devin/Windsurf invokes `@sdlc-<id>`, and fallback harnesses use `"run skill sdlc-<id>"`. Each alias enforces the 5-part anti-skip contract (`aliases/sdlc-*/ALIAS.md`).

## 2. Vendored `/addyosmani/*` Commands (10)

| Slash ID | Status | Missing `agent-skills:*` refs |
|---|---|---|
| `/addyosmani/a11y` | **ready** | — (`accessibility-engineering` vendored) |
| `/addyosmani/constraints` | **ready** | — (`constraint-driven-development` vendored) |
| `/addyosmani/ship` | **ready** | — (`shipping-and-launch` vendored) |
| `/addyosmani/webperf` | **ready** | — (no external skill refs) |
| `/addyosmani/build` | reference-only | `debugging-and-error-recovery`, `doubt-driven-development`, `incremental-implementation`, `planning-and-task-breakdown` |
| `/addyosmani/code-simplify` | reference-only | `code-simplification` |
| `/addyosmani/plan` | reference-only | `planning-and-task-breakdown` |
| `/addyosmani/review` | reference-only | `code-review-and-quality` |
| `/addyosmani/spec` | reference-only | `spec-driven-development` |
| `/addyosmani/test` | reference-only | `browser-testing-with-devtools` |

Reference-only = read as a checklist; auto-invocation of the missing skill will not resolve until vendored.

**Non-Interference Rule:** `sdlc-auto-route` runs only on `/sdlc` or open-ended requests. Explicit workflow-length or phase commands always override it — never re-classified, expanded, or downgraded.

## 3. "If You Want X → Run Y" Cheat Sheet (15)

| # | Situation | Run |
|---|---|---|
| 1 | Tiny typo / ≤50-line fix | `/sdlc-fast` |
| 2 | Fuzzy idea, nothing written yet | `/sdlc-plan` → `/sdlc-design` |
| 3 | Risky API experiment, unsure it's feasible | `/sdlc-spike` (throwaway, timeboxed) |
| 4 | Design critique before committing | `/sdlc-design-review` — **fresh session** |
| 5 | Concurrency bug | `/sdlc-build` (`systematic-debugging`, `principle-separate-before-serializing-shared-state`) |
| 6 | Flaky test | `/sdlc-test` — fix it; never skip/delete (`TEST_DIFF_VERDICT` enforces) |
| 7 | Feature merged but nothing proves it at runtime | `/sdlc-verify-create` |
| 8 | Auth / payments PR to review | `/sdlc-review` + `/sdlc-blast-radius` — **fresh session** |
| 9 | Stuck after 2 failed CI rounds | Stop → `principle-attack-the-premise` → escalate via `/sdlc-plan` (or ask `/sdlc-tutor`) |
| 10 | Pre-launch checklist & rollback plan | `/sdlc-deploy` |
| 11 | Live incident | `/sdlc-operate` (Rung 1 read-only first) |
| 12 | Stale docs / manifest drift / weekly check | `/sdlc-feedback` (CI: `drift-report.yml` opens `[drift]` issue) |
| 13 | Same agent mistake keeps recurring | `/sdlc-feedback` (`retro`, `correct`, `principle-encode-lessons-in-structure`) |
| 14 | Stateful logic needs a hard guarantee | `/sdlc-statechart` + `/sdlc-formal-create` |
| 15 | "I'm lost / teach me this workflow" | `/sdlc-tutor start` (or `/sdlc-tutor <stage-number>`) |

## See Also

- [USER_GUIDE.md](USER_GUIDE.md) — beginner-to-advanced walkthrough
- [AGENT_GUIDE.md](AGENT_GUIDE.md) — what agents do per phase
- [../AGENTS.md](../AGENTS.md) — routing table and safety invariants
