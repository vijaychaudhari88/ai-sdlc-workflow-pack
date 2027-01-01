# User Guide — ai-sdlc-workflow-pack

Human-facing playbook: install in 5 minutes, understand the mental model, pick a track, and run a change end to end.

## 1. Quick Start (5 Minutes)

```sh
# From inside the pack repo — preview, touches nothing (default: --preset full --harness universal)
./scripts/install.sh --target /path/to/your/project --dry-run

# Install the portable full pack (113 skills + sdlc-auto-route, 6 scripts incl. handoff.py,
# 10 checklists/templates, vendor/, .githooks/ templates, docs/CONTROL_PLANES.md)
./scripts/install.sh --target /path/to/your/project

# Or use a lighter preset / specific CLI harness list
./scripts/install.sh --preset recommended --harness opencode,claude,dsh --claude-md off --target /path/to/your/project

# Or install globally (~/.agents + ~/.config/opencode)
./scripts/install.sh --global
```

Verify isolation and integrity:

```sh
./scripts/check_clean_profile.sh --check   # expect: 11 sdlc agents, 25 /sdlc* commands → PASS
./scripts/local-ci.sh                      # expect: ALL CHECKS PASS
```

Open your project in OpenCode v2.6.7 (or any Tier 0/1 harness) and type `/sdlc`.

### Daily Flow: Just Remember `/sdlc` (or `continue`)

- **Start:** `/sdlc <task>` classifies `fast` vs `full`, prints the checklist, and hands off to Phase 1.
- **Resume:** `/sdlc` (empty args), `/sdlc next`, or `continue` reads `.sdlc-state/<branch>.json` and repo artifacts (CLI: `python3 scripts/handoff.py next`) so you never have to remember which phase you left off on.
- **Reply:** Answer `1` (Continue), `2` (Optional deeper check), or `3` (Explain via `/sdlc-tutor`). When Phase `3b` or `7` asks for a fresh session, open a new chat and paste `/sdlc continue`.
- **Decluttered menu (optional):** Pass `--command-view slim` to `install.sh` to expose only `/sdlc`, `/sdlc-fast`, `/sdlc-full`, and `/sdlc-tutor` (default `full` installs all `25 + 56 + 10` on OpenCode or `63` router+alias `SKILL.md` on skill harnesses). Pass `--aliases-in-slim` to keep the 56 numbered aliases visible alongside the 4 slim entry commands.
- **Numbered aliases (step-by-step):** Run `/sdlc-0`..`/sdlc-9` or `/sdlc-fb` (or sub-steps like `/sdlc-0-1`, `/sdlc-3b-1`, `/sdlc-5-3`). Codex invokes `$sdlc-<id>`, Devin/Windsurf invokes `@sdlc-<id>`, and fallback harnesses use `"run skill sdlc-<id>"`. On Antigravity, prefer `--skill-tier core` or `standard` to stay within the 20,000-token customization budget.

### What `/sdlc-foundation` Creates

`install.sh` creates the pack layers in the target repo; `/sdlc-foundation` then scaffolds the project-specific Phase 0 contracts:

```text
<repo>/
├── AGENTS.md                 # installed operating contract (profile rules + non-interference)
├── .sdlc-profile.json        # optional, from install.sh --profile <name>
├── docs/profile.md           # optional, human/agent profile summary
├── .opencode/skills/sdlc-auto-route/SKILL.md   # always shipped
├── .agents/skills/           # 14 core / 36 standard / 113 full (--skill-tier)
├── CONSTRAINTS.md            # Phase 0: quality bar, check order, model-tier budget
├── GLOSSARY.md               # Phase 0: domain terms
├── docs/adr/                 # Phase 0: architecture decision records
├── docs/designs/             # Phase 0: specs & designs
└── <module>/README.md        # Phase 0: bottom-up directory contracts (interfaces, invariants, side effects)
```

## 2. How the Pack Works (Mental Model)

**10-phase closed loop (0–9):** Foundation → Plan → (optional Spike) → Design → Decompose → Build ⇄ Test → Review → Deploy → Operate → Feedback back into Plan. One phase, one owner agent, one command. Details: [sdlc-blueprint.md](sdlc-blueprint.md).

**Inner Loop (Build ⇄ Test):** when CI fails, `sdlc-coding`/`sdlc-qa` repair together for at most **2 CI retry rounds** plus step/turn/time/token caps. On exhaustion: stop, write evidence, escalate — never weaken tests.

**Outer Loop (2-job Safe Outputs):** repo automation never mixes a write token with untrusted input. Job 1 (read-only) sanitizes and emits schema-validated JSON; job 2 (`issues: write`) applies allowlisted actions only. Live in `safe-triage.yml` and `drift-report.yml`.

**5 Human Checkpoints:**

| Gate | Who approves |
|---|---|
| Plan scope & track | **Product owner** |
| Design sign-off | **Tech lead** |
| PR merge | **Engineer** (author ≠ approver) |
| Production release | **Release manager** |
| Incident ownership | **On-call engineer** |

**Team Mode vs Solo Mode:**
- **Team Mode** — separate reviewer approves the PR; CODEOWNERS protects `AGENTS.md`, `.agents/`, `.opencode/`, `vendor/`, `scripts/`, `.github/`; a protected `production` environment gates releases.
- **Solo Mode** — no second human? Run `/sdlc-design-review` and `/sdlc-review` in a **fresh isolated session** (`./scripts/check_clean_profile.sh`) so the reviewer sees only spec + diff + evidence, never the author's rationale.

## 3. Choosing the Right Adaptive Track

| | Fast Track | Standard Track | High-Assurance Track |
|---|---|---|---|
| Trigger | ≤50 changed lines, low risk | Multi-file feature / normal change | Auth, payments, schema, regulated, cross-service |
| Flow | Brief Phase 1 → 5 → 6 → 7 → 8 | Phases 1 → 3 → 4 → 5 → 6 → 7 → 8 → 9 | Full 0–9 + `arena`, `interrogate`, `blast-radius`, `statechart`; dual verdicts; zero auto-approval |
| Examples | Fix a typo, tweak a log line, update README, one-line config change | Add a CSV export endpoint with tests, new CLI flag, dashboard widget, refactor a module | Change login middleware, payments schema migration, OAuth callback, rate limiter touching authorization |
| Start with | `/sdlc-fast` | `/sdlc-standard` | `/sdlc-high-assurance` |
| Verification | Tier A + B | A + B + D | A + B + C + D (see [verification-ladder.md](verification-ladder.md)) |

When unsure, run `/sdlc` — the router classifies and tells you the track.

## 4. End-to-End Walkthrough

Realistic example: *"Add CSV export to the reports endpoint."*

```text
1.  Raw idea / issue text
    → paste into /sdlc-plan            (sdlc-triage sanitizes untrusted text, scores readiness,
                                        picks Standard track)            GATE: Product owner
2.  /sdlc-design                       (sdlc-architect writes spec, dependency map, blast radius)
    → /sdlc-design-review              in a FRESH session (zero-context critique)   GATE: Tech lead
3.  /sdlc-decompose                    (sdlc-planner: context-sized tasks mapped to acceptance criteria)
4.  /sdlc-build                        (sdlc-coding: TDD, bounded Auto retry ≤2 CI rounds)
    ⇄ /sdlc-test                       (sdlc-qa: proof hub, test-diff attestation)
    → optional /sdlc-verify-create     (freeze a verify-<app> skill for the new endpoint)
5.  /sdlc-review                       in a FRESH session (Merge Evidence Packet;
                                        author ≠ approver)               GATE: Engineer
6.  /sdlc-deploy                       (sdlc-release: flag ladder, rollback plan) GATE: Release manager
7.  /sdlc-operate                      (sdlc-sre: Rung 1 read-only RCA, drift watch) GATE: On-call
8.  /sdlc-feedback                     (drift/incident → prioritized Plan issue)     GATE: Product owner
```

Stuck anywhere? `/sdlc-tutor design` explains the current stage, why it exists, and the exact next command — without editing files.

## 5. Using the Original Vendored Skills Directly

| What | Where | Use it for |
|---|---|---|
| Karpathy baseline | `.agents/skills/karpathy-guidelines/` | Coding behavior defaults for any agent/human |
| 24 `principle-*` skills | `.agents/skills/principle-*/` | Load by exact ID on demand (`principle-prove-it-works`, `principle-attack-the-premise`, `principle-guard-the-context-window`, …) |
| 8 standalone rules docs | `.agents/rules/` | CLAUDE.md / CURSOR.md / egm / 08-principles — editor-level conventions |
| 10 `/addyosmani/*` commands | `.opencode/commands/addyosmani/` | A11y, perf, planning, review, ship playbooks |

**Reference-only caveat:** 6 of the 10 `/addyosmani/*` commands (`build`, `code-simplify`, `plan`, `review`, `spec`, `test`) cite 8 unvendored `agent-skills:*` IDs (`browser-testing-with-devtools`, `code-review-and-quality`, `code-simplification`, `debugging-and-error-recovery`, `doubt-driven-development`, `incremental-implementation`, `planning-and-task-breakdown`, `spec-driven-development`). They are **reference-only** until those skills are vendored — read them as checklists; don't expect auto-invocation. `a11y`, `constraints`, `ship`, `webperf` are fully resolvable. Status table: [COMMAND_REFERENCE.md](COMMAND_REFERENCE.md).

## 6. Common Pitfalls & Troubleshooting

- **Never co-trigger competing routers** — `using-superpowers`, `brainstorming`, `poteto-mode`, `using-agent-skills` are explicitly denied on every `sdlc-*` agent. If a session starts summoning them, you're outside the pack's routing; restart with `/sdlc`.
- **Fresh sessions for reviews** — Goldfish-effect kills zero-context review. `/sdlc-design-review` and `/sdlc-review` in a *new* session; never paste the author's rationale in.
- **`verify-<app>` at feature checkpoints, not every typo** — Tier B verification costs tokens; run `/sdlc-verify-create` when a feature lands and `/sdlc-verify-maintain` when `covered_paths` change (`scripts/check_verify_drift.py` tells you). Typos only need Tier A smoke.
- **2-round auto-retry cap tripped?** Stop. Do not re-roll CI hoping for green. Capture the failing output, run `/sdlc-tutor` if you don't understand the failure, apply `principle-attack-the-premise` (is the plan still right?), then escalate at the human gate via `/sdlc-plan`.
- **Command not found / wrong agent** — verify install counts: `ls .opencode/commands/sdlc*.md | wc -l` (25), `ls .opencode/agents/sdlc-*.md | wc -l` (11), then `./scripts/check_clean_profile.sh --check`.
- **CI red on `verify_vendor_integrity`** — a vendored file drifted or was excluded from git (see `.gitignore` anchoring: `/triage/` etc. must stay root-anchored). Restore the file; never edit vendored content.

## 7. Project-Type Profiles

Install with `--profile` when you want project-specific `verify_stack`, protected manifests, and release/recovery rules in `.sdlc-profile.json` + `docs/profile.md` (agents read them automatically):

```sh
./scripts/install.sh --profile android --target /path/to/repo
./scripts/install.sh --profile web --profile backend-api --target /path/to/repo   # stacked, deduped
```

9 built-in profiles: `web`, `android`, `ios`, `macos`, `windows`, `linux`, `cli-scripts`, `backend-api`, `library-sdk`. Android ships a deep verification guide at `docs/profiles/android.md`; see [docs/profiles/README.md](docs/profiles/README.md) for the index and custom profiles.

## 8. Workflow Length: `fast` vs `full` & Non-Interference

`/sdlc` invokes the pack-owned `sdlc-auto-route` skill (`.opencode/skills/sdlc-auto-route/SKILL.md`) to choose a workflow-length profile, copy its phase checklist verbatim, surface `.sdlc-profile.json`, and hand off to one owner:

| Profile | Command | Phases | When |
|---|---|---|---|
| `fast` (`profiles/workflows/fast.json`) | `/sdlc-fast` | 1 → 5 → 6 → 7 → 8 | ≤50 lines, 1–2 files, clear fix, no auth/payments/schema/CI/security/public API |
| `full` (`profiles/workflows/full.json`) | `/sdlc-full` | 0 → 9 (Phase 2 conditional) | multi-file, new feature/API, uncertain feasibility, or high-risk boundary |

**Non-Interference Rule:** explicit workflow-length or phase commands (`/sdlc-fast`, `/sdlc-full`, `/sdlc-standard`, `/sdlc-high-assurance`, `/sdlc-plan`, …) always override `sdlc-auto-route` — it yields immediately and never re-classifies, expands, or downgrades your choice.

## Read Next

- [COMMAND_REFERENCE.md](COMMAND_REFERENCE.md) — every command, when to use/skip, cheat sheet
- [AGENT_GUIDE.md](AGENT_GUIDE.md) — what the agents themselves are told
- [architecture.md](architecture.md) · [security-and-permissions.md](security-and-permissions.md) · [adoption-stacks.md](adoption-stacks.md) · [CONTROL_PLANES.md](CONTROL_PLANES.md)
