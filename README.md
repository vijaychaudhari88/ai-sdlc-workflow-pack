# ai-sdlc-workflow-pack

OpenCode-native **AI Agent SDLC & CI/CD Workflow Skills Pack** for OpenCode v2.6.7. It vendors original upstream skills, `principle-*` skills, standalone principles, slash commands, personas, playbooks, and checklists **byte-for-byte** (tracked in `VENDOR_MANIFEST.json`), then layers a single-owner, human-gated SDLC process on top:

- **17 OpenCode V2 agents** (11 `sdlc-*` phase owners + 6 read-only `egm-*` Goldfish reviewers, max 2 parallel per wave) with deny-first `permissions` arrays
- **25 custom `/sdlc-*` slash commands** (incl. `/sdlc-full` + `/sdlc-tutor` self-coach) — one phase, one owner, one command
- **SHA-pinned GitHub Actions** (40-char commit SHAs, least-privilege `permissions`, `persist-credentials: false`)
- **Deterministic local-first CI** — `./scripts/local-ci.sh`, zero secrets, zero global installs
- **Safe Outputs outer loop** — read-only job emits schema-validated JSON; write-token job applies allowlisted actions only

## Quick Inventory

| Component | Count | Location |
|---|---|---|
| Verbatim skills (incl. 24 `principle-*`) | **113** | `.agents/skills/` |
| Verbatim rules docs | **8** | `.agents/rules/` |
| Original upstream commands | **10** | `.opencode/commands/addyosmani/` |
| Custom SDLC commands | **25** | `.opencode/commands/sdlc*.md` |
| OpenCode V2 agents | **17** | `.opencode/agents/` (`11 sdlc-*` + `6 egm-*`) |
| Deterministic scripts (10 Python + 3 shell) | **13** | `scripts/` |
| SHA-pinned workflows | **5** | `.github/workflows/` |
| Templates | **9** | `templates/` |

## Install (All 4 Layers, One Command)

```sh
./scripts/install.sh --target /path/to/repo                          # full install (113 skills)
./scripts/install.sh --target /path/to/repo --skill-tier standard    # 41 skills (+ profile recommended)
./scripts/install.sh --target /path/to/repo --skill-tier core        # 14 minimal skills
./scripts/install.sh --target /path/to/repo --dry-run                # preview only
./scripts/install.sh --global                                        # ~/.agents + ~/.config/opencode
```

Layers: 1) skills → `.agents/skills/` (prunable via `--skill-tier core|standard|full`) · 2) rules → `.agents/rules/` · 3) commands → `.opencode/commands/` · 4) agents → `.opencode/agents/` (`11 sdlc-*` + `6 egm-*`), plus `.opencode/skills/sdlc-auto-route/`, the 6 runtime-required `vendor/agents/egm/*.md` personas, and `AGENTS.md`. `--force` backs up before replacing. Details: [docs/installation.md](docs/installation.md).

## Multi-Harness Support (8 AI Coding Tools)

Same canonical sources, generated per host — never forked:

```sh
./scripts/install.sh --harness all --target /path/to/repo     # opencode + 7 adapters
./scripts/install.sh --harness claude --target /path/to/repo  # Claude Code only
./scripts/install.sh --harness gemini --target /path/to/repo  # Gemini CLI only (TOML {{args}})
```

Supports **opencode, claude, codex, antigravity, cursor, copilot, gemini, windsurf** via `scripts/export_harnesses.py` + `scripts/install.sh --harness`. Full matrix, permission-parity caveats, and zero-context isolation rules: [docs/HARNESS_COMPATIBILITY.md](docs/HARNESS_COMPATIBILITY.md).

## Project-Type Profiles (9 Built-In, Stackable)

Thin declarative overlays under `profiles/*.json` — never fork vendored skills. Pick one or stack many:

```sh
./scripts/install.sh --profile android --target /path/to/repo
./scripts/install.sh --profile web --profile backend-api --target /path/to/repo
```

Installs `<target>/.sdlc-profile.json` + `<target>/docs/profile.md` (plus `docs/profiles/android.md` for Android). All 9: `web`, `android`, `ios`, `macos`, `windows`, `linux`, `cli-scripts`, `backend-api`, `library-sdk`. Index & deep Android guide: [docs/profiles/README.md](docs/profiles/README.md).

## Core Routing: `/sdlc` Auto-Router

| Command | Phase | Owner agent | Human gate |
|---|---|---|---|
| `/sdlc` | Auto-Router | `sdlc-router` | auto-selects `fast` / `full` via `sdlc-auto-route` |
| `/sdlc-fast`, `/sdlc-full` | Workflow length | `sdlc-router` | explicit profile; `sdlc-auto-route` yields (non-interference) |
| `/sdlc-foundation` | 0 | `sdlc-foundation` | context & constraints confirmed |
| `/sdlc-plan`, `/sdlc-feedback` | 1 / Loop | `sdlc-triage` | **Product owner** |
| `/sdlc-spike` | 2 (optional) | `sdlc-spike` | timeboxed, disposable |
| `/sdlc-design`, `/sdlc-design-review`, `/sdlc-statechart` | 3 | `sdlc-architect` | **Tech lead** |
| `/sdlc-decompose` | 4 | `sdlc-planner` | context-sized task list |
| `/sdlc-build` | 5 | `sdlc-coding` | bounded Auto retry (max 2 CI rounds) |
| `/sdlc-test`, `/sdlc-verify-*`, `/sdlc-formal-*` | 6 | `sdlc-qa` | proof hub + test-diff attestation |
| `/sdlc-review`, `/sdlc-blast-radius` | 7 | `sdlc-review` | **Engineer**; author ≠ approver |
| `/sdlc-deploy` | 8 | `sdlc-release` | **Release manager**; flags + rollback |
| `/sdlc-operate` | 9 | `sdlc-sre` | **On-call**; Rung 1 read-only RCA |
| `/sdlc-tutor` | Self-teach | `sdlc-router` | none — explains stage/why/next, never edits |

Also: `/sdlc-help`, `/sdlc-standard`, `/sdlc-high-assurance` (track shortcuts), and 10 `/addyosmani/*` commands (4 ready, 6 reference-only pending `agent-skills:*` vendoring). Workflow-length profiles: `profiles/workflows/fast.json`, `profiles/workflows/full.json`. **Non-Interference Rule:** explicit workflow-length or phase commands always override `sdlc-auto-route`.

## CI Workflows (SHA-Pinned)

| Workflow | Trigger | Purpose |
|---|---|---|
| `validate-pack.yml` | push/PR to `main`, `workflow_dispatch` | runs `./scripts/local-ci.sh` (integrity, skills, evals, pins, drift) |
| `pr-guardrails.yml` | `pull_request` | `CODE_PROTECTED` / `TEST_DIFF` / `MANIFEST` verdicts + pin audit on workflow changes |
| `base-branch-verify.yml` | `pull_request` | PR evals vs **unmodified base-branch** `evals/` + `scripts/` (anti-weakening) |
| `safe-triage.yml` | `issues` | sanitized issue body → allowlisted labels via 2-job Safe Outputs |
| `drift-report.yml` | weekly Mon 09:00 UTC | integrity/verify drift scan → single reviewable `[drift]` issue |

## Read Next

- **[docs/USER_GUIDE.md](docs/USER_GUIDE.md)** — start here: 5-minute quick start, mental model, track decision table, end-to-end walkthrough
- **[docs/AGENT_GUIDE.md](docs/AGENT_GUIDE.md)** — AI-agent operating manual: phase contract, permission table, handoff artifacts, self-teaching footer
- **[docs/COMMAND_REFERENCE.md](docs/COMMAND_REFERENCE.md)** — all 25 `/sdlc*` + 10 `/addyosmani/*` commands and the 15-row cheat sheet
- **[docs/HARNESS_COMPATIBILITY.md](docs/HARNESS_COMPATIBILITY.md)** — 8-harness support matrix, permission parity, zero-context isolation
- [AGENTS.md](AGENTS.md) — operating contract, routing table, hard safety invariants
- [SECURITY.md](SECURITY.md) — Rule of Two, isolation, telemetry opt-out, vendored-script caution
- [docs/](docs/) — [architecture](docs/architecture.md) · [installation](docs/installation.md) · [security & permissions](docs/security-and-permissions.md) · [verification ladder](docs/verification-ladder.md) · [adoption stacks](docs/adoption-stacks.md) · [blueprint](docs/sdlc-blueprint.md)
- [templates/](templates/) — TICKET, SPEC, ADR, GLOSSARY, MERGE_EVIDENCE, RELEASE_PLAN, DRIFT_REPORT, POSTMORTEM
- [evals/](evals/) — synthetic fixtures + 30–50 historical-PR freeze template
- [VENDOR_MANIFEST.json](VENDOR_MANIFEST.json) — source repos, 40-char SHAs, SHA-256 digests (196 destination paths)

## Status

- [x] **Step 1** — Environment/schema discovery and architecture decisions
- [x] **Step 2 / 2b** — Command smoke test, verbatim vendoring, foundation scaffold
- [x] **Step 3** — `AGENTS.md`, 11 SDLC agents, `/sdlc-*` commands (clean-profile verified)
- [x] **Step 4** — 11 scripts, evals, local-first CI, 4-layer `install.sh`, opt-in `lefthook.yml`
- [x] **Step 5** — 5 SHA-pinned workflows, `docs/` guides, README v1.0
- [x] **Step 6** — Initial commit, `gh repo create vijaychaudhari88/ai-sdlc-workflow-pack`, push
- [x] **Step 7** — `docs/USER_GUIDE.md`, `docs/AGENT_GUIDE.md`, `docs/COMMAND_REFERENCE.md`, `/sdlc-tutor` (24 commands)
- [x] **Step 8** — `scripts/export_harnesses.py`, `install.sh --harness` (8 targets), `docs/HARNESS_COMPATIBILITY.md`
- [x] **Step 10** — `fast`/`full` workflow profiles, `sdlc-auto-route` skill, `/sdlc-full`, non-interference rule (25 commands)
- [x] **Step 11** — Fresh-context subagents (6 `egm-*` Goldfish, max-2 wave cap), `--skill-tier core|standard|full` (`14/41/113`), inline-return override, and E2E smoke-test fixes (`c74cb91`)
