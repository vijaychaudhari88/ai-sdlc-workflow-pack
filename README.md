# ai-sdlc-workflow-pack

> **Installing via an AI agent?** Follow [AGENT_INSTALL.md](AGENT_INSTALL.md) (`--detect --json` → 6-question prompt → `--preset full --harness universal` default).

OpenCode-native **AI Agent SDLC & CI/CD Workflow Skills Pack** for OpenCode v2.6.7. It vendors original upstream skills, `principle-*` skills, standalone principles, slash commands, personas, playbooks, and checklists **byte-for-byte** (tracked in `VENDOR_MANIFEST.json`), then layers a single-owner, human-gated SDLC process on top:

- **17 OpenCode V2 agents** (11 `sdlc-*` phase owners + 6 read-only `egm-*` Goldfish reviewers, max 2 parallel per wave) with deny-first `permissions` arrays
- **25 canonical `/sdlc-*` slash commands + 56 numbered `/sdlc-<phase>[-<step>]` aliases** (`81` exported on OpenCode in `full` view; `63` router+alias `SKILL.md` on skill harnesses; `4` in `slim` unless `--aliases-in-slim`) — one phase, one owner, one command
- **SHA-pinned GitHub Actions** (40-char commit SHAs, least-privilege `permissions`, `persist-credentials: false`)
- **Deterministic local-first CI** — `./scripts/local-ci.sh`, zero secrets, zero global installs
- **Safe Outputs outer loop** — read-only job emits schema-validated JSON; write-token job applies allowlisted actions only

## Quick Inventory

| Component | Count | Location |
|---|---|---|
| Verbatim skills (incl. 24 `principle-*`) | **113** | `.agents/skills/` *(+ pack-owned `sdlc-auto-route`)* |
| Verbatim rules docs | **8** | `.agents/rules/` |
| Original upstream commands | **10** | `.opencode/commands/addyosmani/` |
| Custom SDLC commands | **25** (+ **56** aliases) | `.opencode/commands/sdlc*.md` + `aliases/sdlc-*/ALIAS.md` |
| OpenCode V2 agents | **17** | `.opencode/agents/` (`11 sdlc-*` + `6 egm-*`) |
| Deterministic scripts (15 Python + 3 shell) | **18** | `scripts/` *(6 runtime helpers incl. `handoff.py`)* |
| Opt-in Git hooks | **2** | `.githooks/` (`pre-commit`, `pre-push`) |
| SHA-pinned workflows | **6** | `.github/workflows/` |
| Templates | **11** | `templates/` |
| Lazy-loaded checklists | **7** | `docs/checklists/` |
| Project-type profiles | **9** | `profiles/` *(stackable)* |

## Prerequisites

- **Git** and **Python 3** (stdlib only for runtime helpers and `install.sh` stamping; `PyYAML` is required for non-`opencode` harness export, `--skill-tier core|standard`, and pack-repo validators like `validate_skills.py` / `local-ci.sh`). Bare default `opencode` (`full`) without `python3` installs unstamped (no `.sdlc-install.json`, so `--check-upgrade` requires re-running with `python3`).
- **POSIX shell** (`/bin/sh` or `bash`/`zsh`). Quote paths that contain spaces.
- **On Termux / Android:** Ensure `$TMPDIR` is set (pack scripts use `${TMPDIR:-/tmp}` instead of `/tmp`).
- **Rule of thumb:** Install **one method per harness per tool** (do not run both `npx skills add ...` and `install.sh` with skills enabled for the same repo, or skills may load twice).

## Quick Start

```bash
# 1. Clone the pack repo once
git clone https://github.com/vijaychaudhari88/ai-sdlc-workflow-pack.git
cd ai-sdlc-workflow-pack

# 2. Preview what will be installed (default: --preset full --harness universal)
./scripts/install.sh --dry-run --target "/path/to/your/project"

# 3. Run the default portable full-pack install (add --profile <type> if applicable)
./scripts/install.sh --target "/path/to/your/project"

#    Or pick a specific preset/harness list:
./scripts/install.sh --preset recommended --harness opencode,claude,dsh --claude-md off --profile web --target "/path/to/your/project"

# 4. Commit the pack install as its own baseline commit inside your project
#    (recommended so Phase 7 check_protected_diff.py doesn't flag newly installed pack files)
cd "/path/to/your/project"
git add -A && git commit -m "chore: install ai-sdlc-workflow-pack baseline"

# 5. (Optional) Activate harness-blind Git hooks (not mutated by install.sh)
git config core.hooksPath .githooks
```

Details: [docs/installation.md](docs/installation.md).

## How to Choose Your Install Flags

| Flag | Default | Purpose |
| --- | --- | --- |
| `--target <dir>` | `.` | Target project repository root. |
| `--global` | off | Install into global home paths (mainly for OpenCode under `$HOME`). |
| `--preset <full\|recommended\|minimal>` | `full` | `full`: 113 skills + 6 scripts + 11 checklists/templates + full `vendor/` + `.githooks/` + `docs/CONTROL_PLANES.md`. `recommended`: `standard` tier + scripts + checklists + hooks + `CONTROL_PLANES.md` (no full `vendor/`). `minimal`: `core` tier. |
| `--harness <list\|all>` | `universal` | `universal` (clean Tier 0 core), `dsh`, any of the 8 CLIs (`opencode`, `claude`, `codex`, `antigravity`, `cursor`, `copilot`, `gemini`, `windsurf`), comma/repeated lists, or `all` (8 CLI adapters; mirrors `.claude/skills/` unless `--link-skills`). |
| `--profile <type[,type...]>` | none | Repeatable or comma-separated project-type overlay (writes `.sdlc-profile.json` and `docs/profile.md`). |
| `--skill-tier <core\|standard\|full>` | `full` *(via preset)* | Prunes installed `.agents/skills/` (or `.claude/skills/`) to lower startup token cost. |
| `--include-scripts` / `--no-scripts` | on *(full/rec)* | Toggles the **6** runtime guardrail helpers (incl. `handoff.py`) in `<target>/scripts/`. |
| `--include-checklists` / `--no-checklists` | on *(full/rec)* | Toggles the **11** distilled checklists/templates (`security-gate.md`, `ui-review.md`, `ui-native.md`, `ui-craft.md`, `review-lean.md`, `digital-twin.md`, `token-economy.md`, `SPEC-DELTA.md`, `SUBAGENT_BRIEF.md`, `TICKET.md`, `MERGE_EVIDENCE.md`). |
| `--include-vendor` / `--no-vendor` | on *(full)* | Toggles the full `vendor/` archive (`vendor/automations/pstack/` stays dormant and never auto-wired). |
| `--include-hooks` / `--no-hooks` | on *(full/rec)* | Copies `.githooks/pre-commit` and `.githooks/pre-push` templates (does **not** mutate `git config core.hooksPath`). |
| `--claude-md <auto\|on\|off>` | `auto` | Emits `CLAUDE.md` when `claude` is selected (`off` skips it on Claude Code `2.1.277+`, which reads `AGENTS.md` directly). |
| `--command-view <full\|slim>` | `full` | `full` installs all 25 `/sdlc*` + 10 `/addyosmani/*` commands; `slim` emits only the 4 everyday entry commands (`/sdlc`, `/sdlc-fast`, `/sdlc-full`, `/sdlc-tutor`) while keeping all agents and skills. |
| `--link-skills` | off | POSIX opt-in: symlinks `.claude/skills -> ../.agents/skills` to avoid duplicating skill folders. |
| `--local-exclude` | off | Opt-in: appends installed harness dot-dirs, `.sdlc-install.json`, and `.sdlc-state/` to `.git/info/exclude` without editing `.gitignore`. |
| `--no-skills` | off | Skips copying skills (use if you already manage skills with another installer like `npx skills add`). |
| `--no-agents-md` | off | Skips copying root `AGENTS.md`. *(Warning: pointer files like `CLAUDE.md` and `GEMINI.md` reference `@AGENTS.md`.)* |
| `--detect` | off | Read-only target scan: git state, harnesses, control planes (`.t3/`, `.dsh/`, `ORCA_*`), foreign `.agents/skills/`, manifests/profiles, collisions, and symlink hazards. |
| `--json` | off | Emit machine-readable JSON for `--detect`, `--check-upgrade`, and `--upgrade`. |
| `--dry-run` | off | Prints the install/profile/checklist plan without modifying `<target>`. |
| `--force` | off | Backs up existing managed directories/files to a timestamped backup folder before overwriting. |
| `--check-upgrade` | off | Read-only 3-way hash check against `<target>/.sdlc-install.json` (v1 & v2 stamps; writes nothing). |
| `--upgrade` | off | Upgrades unmodified managed files (with backup), migrates v1 stamps to v2, preserves foreign `.agents/skills/` dirs, writes `.pack-new` on local edits, and keeps stale managed files untouched. |
| `--fail-on-conflict` | off | Exit `3` when `--check-upgrade` or `--upgrade` reports conflicts (recommended for CI and automated agents). |
| `-h`, `--help` | — | Prints full usage summary. |

> **Maintainer-only files stay out of target repos:** `VENDOR_MANIFEST.json`, `DISTILL_MANIFEST.json`, `scripts/sync_vendor.py`, `scripts/check_upstream_updates.py`, and `docs/DISTILLATION_GUIDE.md` are not copied into target projects.

## Multi-Harness & Control-Plane Support (`universal`, `dsh`, + 8 CLI Harnesses)

All targets are generated from the same canonical source (`scripts/export_harnesses.py`) — never forked. Tier 1 CLI matrix & isolation rules: [docs/HARNESS_COMPATIBILITY.md](docs/HARNESS_COMPATIBILITY.md). Tier 2 control planes (T3 Code, Orca, Pi / Pi Roam, `dsh`, AntiGem): [docs/CONTROL_PLANES.md](docs/CONTROL_PLANES.md).

### Platform Support & Installed Paths Matrix

*Role permissions are enforced natively on OpenCode; on the other 7 harnesses, role boundaries and the max-2 parallel subagent cap are advisory via generated instructions, so pair them with `scripts/check_protected_diff.py`, `CODEOWNERS`, and CI.*

| Harness | `--harness` | Skills Path | Commands / Prompts / Workflows | Rules / Context Entry | Agents Path | Fresh-Session Isolation |
| --- | --- | --- | --- | --- | --- | --- |
| **OpenCode** *(canonical)* | `opencode` | `.agents/skills/` | `.opencode/commands/` (25 `sdlc*.md` + 10 `addyosmani/*.md`) | `.agents/rules/` + `AGENTS.md` | `.opencode/agents/` (11 `sdlc-*` + 6 `egm-*`) | Native subagents / `check_clean_profile.sh` |
| **Claude Code** | `claude` | `.claude/skills/` *(mirror)* | `.claude/commands/` (25 `sdlc*.md` + 10 `addyosmani/*.md`) | `CLAUDE.md` (`@AGENTS.md`) + `AGENTS.md` | `.claude/agents/` (11 `sdlc-*` + 6 `egm-*`) | `/clear` or new session |
| **OpenAI Codex CLI** | `codex` | `.agents/skills/` | `.codex/prompts/` (25 prompts) | `AGENTS.md` | — *(prompt-scoped)* | New conversation |
| **Antigravity (`agy`)** | `antigravity` | `.agents/skills/` (`63` router+alias) | legacy opt-in `.agents/workflows/` (`--antigravity-legacy-workflows`) | `.agents/rules/` + `AGENTS.md` | `.agents/agents/` (`17`, opt-out `--no-antigravity-agents`) | New conversation |
| **Cursor** | `cursor` | `.agents/skills/` *(or `.cursor/skills/` via exporter flag)* | `.cursor/commands/` (25 plain Markdown templates) | `.cursor/rules/sdlc-router.mdc` (`alwaysApply: false`) + mirrored `.mdc` + `AGENTS.md` | — *(prompt-scoped)* | New conversation |
| **GitHub Copilot** | `copilot` | `.agents/skills/` | `.github/prompts/` (25 `*.prompt.md`, `mode: agent`) | `.github/copilot-instructions.md` + `AGENTS.md` | — *(prompt-scoped)* | New conversation |
| **Gemini CLI** | `gemini` | `.agents/skills/` | `.gemini/commands/*.toml` (25 TOML files, `{{args}}`) | `GEMINI.md` (`@AGENTS.md`) + `AGENTS.md` | — *(prompt-scoped)* | New conversation |
| **Windsurf** | `windsurf` | `.agents/skills/` | `.windsurf/workflows/` (25 workflows) | `.windsurf/rules/sdlc-router.md` + `egm.md` + `AGENTS.md` | — *(prompt-scoped)* | New conversation |

> **All harnesses note:** Every install that includes `egm-*` agents also copies the 6 persona files into `vendor/agents/egm/` and the pack-owned router skill `.opencode/skills/sdlc-auto-route/SKILL.md` (mirrored into `.claude/skills/` for Claude Code).

### Copy-Paste Commands by Platform

#### 1. OpenCode (Canonical)
```bash
# Project install (recommended balanced setup)
./scripts/install.sh --harness opencode --profile web --skill-tier standard --include-scripts --include-checklists --target "/path/to/repo"

# Global install (OpenCode config under $HOME)
./scripts/install.sh --global --skill-tier core
```

#### 2. Claude Code
```bash
# Project install (mirrors skills into .claude/skills/ and agents into .claude/agents/)
./scripts/install.sh --harness claude --profile web --skill-tier standard --include-scripts --include-checklists --target "/path/to/repo"

# Minimal core tier
./scripts/install.sh --harness claude --skill-tier core --target "/path/to/repo"
```

#### 3. OpenAI Codex CLI
```bash
./scripts/install.sh --harness codex --profile backend-api --skill-tier standard --include-scripts --include-checklists --target "/path/to/repo"
```

#### 4. Antigravity (`agy`)
```bash
./scripts/install.sh --harness antigravity --profile web --skill-tier standard --include-scripts --include-checklists --target "/path/to/repo"
```

#### 5. Cursor
```bash
# Standard install (skills placed in shared .agents/skills/)
./scripts/install.sh --harness cursor --profile web --skill-tier standard --include-scripts --include-checklists --target "/path/to/repo"

# Optional: generate standalone Cursor adapter with skills inside .cursor/skills/
python3 scripts/export_harnesses.py --harness cursor --out "/path/to/export" --include-skills --cursor-skills
```

#### 6. GitHub Copilot
```bash
./scripts/install.sh --harness copilot --profile web --skill-tier standard --include-scripts --include-checklists --target "/path/to/repo"
```

#### 7. Gemini CLI
```bash
./scripts/install.sh --harness gemini --profile web --skill-tier standard --include-scripts --include-checklists --target "/path/to/repo"
```

#### 8. Windsurf
```bash
./scripts/install.sh --harness windsurf --profile web --skill-tier standard --include-scripts --include-checklists --target "/path/to/repo"
```

#### 9. Install All 8 Harnesses Into One Repo
```bash
# Shares .agents/skills/ once across non-Claude harnesses and mirrors .claude/skills/ for Claude Code
./scripts/install.sh --harness all --profile web --skill-tier standard --include-scripts --include-checklists --target "/path/to/repo"
```

#### 10. Avoid Double-Loading Skills (`--no-skills`)
If you already installed skills via `npx skills add` or a marketplace plugin, skip skill copying so they don't load twice:
```bash
./scripts/install.sh --harness claude --no-skills --profile web --target "/path/to/repo"
```

#### 11. Safe Reinstall Over an Existing Pack (`--force`)
```bash
# Creates a timestamped backup directory before replacing managed paths
./scripts/install.sh --harness opencode --profile web --skill-tier standard --force --target "/path/to/repo"
```

#### 12. Standalone Adapter Export (Without Installing Into a Repo)
`adapters/` is gitignored so generated exports never bloat the pack repository:
```bash
# Preview export across all 8 harnesses
python3 scripts/export_harnesses.py --harness all --out adapters --dry-run

# Generate into a throwaway folder (with skills)
python3 scripts/export_harnesses.py --harness all --out "/path/to/adapters" --include-skills

# Flat export into a single directory (available flags: --flat, --cursor-skills, --skip-agents-md)
python3 scripts/export_harnesses.py --harness gemini --out "/path/to/target" --flat --include-skills
```

## Skill Tiers & Startup Token Savings

Use `--skill-tier` to right-size how many vendored skills get copied into `.agents/skills/` (or `.claude/skills/`):

| Tier | Skills Installed | Best For |
| --- | --- | --- |
| `core` | **14** vendored + `sdlc-auto-route` | Solo repos, prototypes, tight context/quota limits |
| `standard` | **41** base *(+ active `--profile` `recommended_skills`)* + `sdlc-auto-route` | Day-to-day feature teams and full-stack repos |
| `full` *(default)* | All **113** vendored + `sdlc-auto-route` *(~8,146 passive tokens)* | High-assurance, formal verification, or exploring every skill |

Check live offline estimates anytime inside the pack repo:
```bash
python3 scripts/validate_skills.py --token-bill
```
*(Offline heuristic using Opus-class byte divisors; ~7.4% mean error and up to ±40% worst-case per-file variance.)*

## Project-Type Profiles (9 Built-In, Stackable)

Thin declarative overlays under `profiles/*.json` configure `verify_stack`, protected `manifests`, `release_model`, and `recommended_skills` without modifying vendored skills. Index & deep Android guide: [docs/profiles/README.md](docs/profiles/README.md).

| Profile ID | Target Project | Recovery Model |
| --- | --- | --- |
| `web` | SPAs, SSR, full-stack web apps | Rollback + feature flags |
| `backend-api` | REST/GraphQL/gRPC services & workers | Canary rollback + DB expand/contract |
| `android` | Native Android (Kotlin/Compose), Flutter, RN-Android *(ships `docs/profiles/android.md`)* | Halt rollout + higher `versionCode` hotfix |
| `ios` | iOS / iPadOS (Swift/SwiftUI, cross-platform) | Pause phased release + hotfix |
| `macos` | macOS desktop apps | Phased/Sparkle rollback or halt |
| `windows` | Windows desktop apps | Revert installer + versioned hotfix |
| `linux` | Linux desktop apps & daemons | Package/channel rollback |
| `cli-scripts` | CLI tools, shell/Python/Node automation | Yank version + revert tag |
| `library-sdk` | Reusable packages, SDKs, frameworks, plugins | Deprecate/yank (never rewrite tags) |

```bash
# Single profile (also copies docs/profiles/android.md when android is selected)
./scripts/install.sh --profile android --harness opencode --skill-tier standard --target "/path/to/android-app"

# Stacked monorepo profiles (repeatable or comma-separated)
./scripts/install.sh --profile web --profile backend-api --harness claude --skill-tier standard --target "/path/to/monorepo"
./scripts/install.sh --profile android,ios --harness cursor --skill-tier standard --target "/path/to/mobile-app"
```
When multiple profiles are stacked, `.sdlc-profile.json` and `docs/profile.md` merge lists cleanly and keep each profile's release rule in a combined `release_model` array — review which recovery rule governs each release.

## How to Use the Workflow

### 1. Daily Flow: Just Remember `/sdlc` (or `continue`)

- **Start a task:** Run `/sdlc <describe your task>`. `sdlc-auto-route` classifies it as **`fast`** or **`full`**, prints the checklist, and hands off to **one** owner agent. Ambiguous prompts default safely to **`full`**.
- **Resume anytime:** Run `/sdlc` (no args), `/sdlc next`, or type `continue` (CLI/non-slash harnesses: `python3 scripts/handoff.py next`). It reads `.sdlc-state/<branch>.json` first, then falls back to repo artifacts — zero memory guesswork across sessions or tools.
- **Reply `1` / `2` / `3`:** Every turn ends with a `[0✓..9·]` progress strip (`1` = Continue, `2` = Optional, `3` = Explain via `/sdlc-tutor`). At fresh-session gates (`3b`, `7`), open a new chat and paste `/sdlc continue`.
- **Override the router anytime:** Explicit commands (`/sdlc-fast`, `/sdlc-full`, `/sdlc-standard`, `/sdlc-high-assurance`, or any phase command) make `sdlc-auto-route` **immediately yield**.

Workflow-length profiles: `profiles/workflows/fast.json`, `profiles/workflows/full.json`.

### 2. Typical End-to-End Loops

- **Small bug fix / typo (`≤ ~50` lines):**
  `/sdlc-fast <fix description>` → brief plan → build + test → fresh review → PR approval.
- **Standard feature or API change:**
  `/sdlc-foundation` *(once per repo)* → `/sdlc-plan` → `/sdlc-design` → `/sdlc-design-review` *(fresh session!)* → `/sdlc-decompose` → `/sdlc-build` → `/sdlc-test` → `/sdlc-review` *(fresh session!)* → `/sdlc-deploy`.
- **High-risk change (auth, billing, schema, cross-service):**
  `/sdlc-high-assurance <task>` — adds `/sdlc-blast-radius` runnable proof, `/sdlc-statechart` / formal checks where stateful, and strict human sign-offs (author ≠ approver).
- **Lost or learning:**
  Run `/sdlc-help <question>` or `/sdlc-tutor <topic>` (read-only; never edits files).

### 3. Complete Slash Command Reference (25 Commands)

*(Prefix/invocation format varies by host — for example, `/sdlc-plan` in OpenCode/Claude/Antigravity, or selecting the matching prompt/workflow in Codex/Cursor/Copilot/Gemini/Windsurf.)*

| Group | Command | Owner Agent | Purpose |
| --- | --- | --- | --- |
| **Router & Help** | `/sdlc` | `sdlc-router` | Auto-classifies task into `fast` or `full`, prints checklist & handoff packet |
| | `/sdlc-help` | `sdlc-router` | Read-only advice on which command or skill fits |
| | `/sdlc-tutor` | `sdlc-router` | Explains the current stage, why it exists, and what to run next |
| | `/sdlc-fast` | `sdlc-router` | Forces `fast` workflow (Phases 1 → 5 → 6 → 7 → 8; cap 1 retry) |
| | `/sdlc-full` | `sdlc-router` | Forces `full` workflow (Phases 0–9; cap 2 retries) |
| | `/sdlc-standard` | `sdlc-router` | Standard multi-file feature / API track |
| | `/sdlc-high-assurance` | `sdlc-router` | Full proof-gated track for auth, payments, schema, cross-service work |
| **Phase 0** | `/sdlc-foundation` | `sdlc-foundation` | Repo contracts, `GLOSSARY.md`, `CONSTRAINTS.md`, readiness setup |
| **Phase 1 & Loop** | `/sdlc-plan` | `sdlc-triage` | Sanitize intake, clarify scope, **Product Owner** gate |
| | `/sdlc-feedback` | `sdlc-triage` | Turn drift reports, incidents, or retros back into queued work |
| **Phase 2** | `/sdlc-spike` | `sdlc-spike` | Time-boxed throwaway prototype on `spike/*` (discard after) |
| **Phase 3** | `/sdlc-design` | `sdlc-architect` | Draft spec, domain terms, ADRs, dependency map → **Tech Lead** gate |
| | `/sdlc-design-review` | `sdlc-architect` *(fresh)* | Zero-context 3-wave EGM Goldfish review & resolution |
| | `/sdlc-statechart` | `sdlc-architect` | TLA+ / Lean 4 → Mermaid statechart visualization |
| **Phase 4** | `/sdlc-decompose` | `sdlc-planner` | Spec-Ready Gate, task breakdown, and brownfield `SPEC-DELTA.md` |
| **Phase 5** | `/sdlc-build` | `sdlc-coding` | Worktree/TDD implementation with bounded auto-retry |
| **Phase 6** | `/sdlc-test` | `sdlc-qa` | Verification hub (unit, live smoke, digital twin, proof receipts) |
| | `/sdlc-verify-create` | `sdlc-qa` | Build project-local `verify-<app>` skill with scratch-break proof |
| | `/sdlc-verify-maintain` | `sdlc-qa` | Re-sync `verify-<app>` after `check_verify_drift.py` flags drift |
| | `/sdlc-formal-create` | `sdlc-qa` | Build formal check (TLA+/Lean 4 or property-based fallback) |
| | `/sdlc-formal-maintain` | `sdlc-qa` | Re-check formal verification contract after covered code changes |
| **Phase 7** | `/sdlc-review` | `sdlc-review` *(fresh)* | Read-only PR review + lazy checklists + Three Landing Questions → **Engineer** gate (author ≠ approver) |
| | `/sdlc-blast-radius` | `sdlc-review` | Runnable safety proof for risky refactors/changes |
| **Phase 8** | `/sdlc-deploy` | `sdlc-release` | Flags, staged rollout, rollback/halt plan → **Release Manager** gate |
| **Phase 9** | `/sdlc-operate` | `sdlc-sre` | Rung 1 read-only RCA, forensics, and SLO triage → **On-Call** gate |

*(OpenCode and Claude Code also expose 10 mirrored `/addyosmani/*` commands: 4 ready, 6 reference-only pending `agent-skills:*` vendoring.)*

### 4. Subagents & 3-Wave Goldfish Review (Max 2 Parallel)

To protect rate limits and avoid context leakage, `/sdlc-design-review` runs **6 read-only `egm-*` reviewers in sequential waves (max 2 parallel)** — waiting for each wave to finish before starting the next:

- **Wave 1:** `egm-design` + `egm-zoom-out` *(architecture & YAGNI)*
- **Wave 2:** `egm-codebase-details` + `egm-comprehension` *(implementation fidelity & naive reader)*
- **Wave 3a:** `egm-inventive-catalyst` *(contradictions & alternatives; finish before 3b)*
- **Wave 3b:** `egm-synthesizer` *(deduplicates Waves 1–3a → inline report; never writes files directly)*

Only `sdlc-architect`, `sdlc-coding`, `sdlc-qa`, and `sdlc-review` can spawn subagents (OpenCode enforces the allowlist natively). If your host runtime blocks nested subagents, orchestrate Level-2 workers directly from the main session in fresh contexts using `templates/SUBAGENT_BRIEF.md`.

### 5. Distilled Lazy-Loaded Checklists & Templates (`--include-checklists`)

These stay out of default installs and are read only when relevant:
- `docs/checklists/security-gate.md` — 7-question false-positive gate, 3-verdict contract, post-DNS SSRF, GitHub Actions script-injection check.
- `docs/checklists/ui-review.md` — 9-pass anti-slop redline, RTL mirroring (with `translateX(-50%)` centering exception), unbriefed AI-visual tells, UX microcopy, form/IME-safe Enter, copy honesty, nesting/media caps, and chart/map resilience *(web/hybrid UI diffs)*.
- `docs/checklists/ui-native.md` — Android Material 3, Apple HIG, shared native hygiene, cross-platform adaptivity/idiom table, and read-only Phase 7 dark/font-scale evidence check *(`android`/`ios` native UI diffs)*.
- `docs/checklists/ui-craft.md` — Phase 7 delta supplement: UI i18n/16px input floor/`lang="tr"`, dark-mode typography and `text-wrap`/`text-box` rules, motion timing/hover hit-box safety, `≤4` working-memory items, and 5 empty-state types *(new/redesigned UI, typography, motion, i18n, or empty states)*.
- `docs/checklists/review-lean.md` — one-line irreversible-harm escalation gate, boundary ±1, expected-load scale, Lean cut tags, `Never cut` rules, `shortcut:`/`DEFERRED:` `no-trigger` grep, `RH-12`/`RH-15`/`PL-2`.
- `docs/checklists/digital-twin.md` — 4-tier external API/webhook test router, fail-closed loopback `BASE_URL`, RFC 9457 `422`/`501`, `E2E_TWIN_UNUSED`, 4-class `no_claim`.
- `docs/checklists/token-economy.md` — terse binary checks for cache order, slice reads, compaction/masking, lazy MCP/UI blindspots, subagent escalation, and zero-token guardrails.
- `templates/SPEC-DELTA.md` — brownfield `ADDED`/`MODIFIED`/`REMOVED` delta spec template.
- `templates/SUBAGENT_BRIEF.md` — standardized delegation brief (`allowed_paths`, `wave_slot`, reload-skip rule).
- `templates/TICKET.md` — sanitized intake ticket template.
- `templates/MERGE_EVIDENCE.md` — PR merge evidence packet (Code Verdict + Test-Diff Verdict).

## Using the Optional Runtime Guardrails (`--include-scripts`)

```bash
# Branch-scoped handoff baton for multi-harness / worktree relays (preserves retry_round)
python3 scripts/handoff.py claim --agent t3:codex --phase 5 --track full
python3 scripts/handoff.py release --agent t3:codex --phase 6 --retry-round 1 --fresh-review --next "/sdlc-review"
python3 scripts/handoff.py status --json
python3 scripts/handoff.py --self-test

# Destructive-command check (exit 0=clean, 3=ASK, 2=BLOCK or ASK with --strict)
python3 scripts/check_careful.py "kubectl delete pod api"
python3 scripts/check_careful.py --strict "git reset --hard HEAD~1"
python3 scripts/check_careful.py --patterns-file ./custom.patterns "my-command"
python3 scripts/check_careful.py --self-test

# Run a verification command with redacted 0600 log + git-fingerprint receipt
# Write --receipt outside the repo (e.g. $TMPDIR/...) or to a .gitignored path so it does not self-stale
python3 scripts/prove_run.py --receipt "$TMPDIR/test-receipt.json" -- npm test
python3 scripts/prove_run.py --verify-receipt "$TMPDIR/test-receipt.json"

# Guard tests, protected paths, and manifests (use --head for committed branch or stage first)
python3 scripts/check_protected_diff.py --head

# Detect stale verify-<app> skills after covered source edits
python3 scripts/check_verify_drift.py --skill .opencode/skills/verify-app/SKILL.md

# Strip hidden prompt-injection markup (HTML comments, <script>, invisible Unicode) from untrusted text
python3 scripts/sanitize_untrusted.py --check triage/raw-issue.md
python3 scripts/sanitize_untrusted.py --out triage/clean-issue.md triage/raw-issue.md
```

> **Hook tip:** When wiring `check_careful.py` into a `PreToolUse` hook or shell wrapper, branch on exit codes `0` (allow) / `3` (`ask`) / `2` (`deny`), or parse `permissionDecision` from JSON stdout — treating all non-zero exits as hard blocks turns every `ASK` into `--strict`.

## Checking & Upgrading an Installed Project (Track C)

Every real install writes `<target>/.sdlc-install.json` with `pack_sha`, active flags, and SHA-256 `managed_hashes`.

```bash
# 1. Read-only upgrade preview (zero writes, zero backup dir)
./scripts/install.sh --check-upgrade --target "/path/to/your/project"

# 2. Apply safe updates (backs up replaced files, preserves local edits as <file>.pack-new,
#    and lists stale managed files without deleting them)
./scripts/install.sh --upgrade --target "/path/to/your/project"

# 3. Review and clean up any conflict files before committing
find "/path/to/your/project" -name '*.pack-new'
```

*(Override saved flags during `--upgrade` by passing `--profile`, `--skill-tier`, `--harness`, `--include-scripts`, or `--include-checklists` explicitly.)*

## Maintainer Workflow (Inside This Pack Repo)

```bash
# Verify pack integrity, schemas, offline manifests, self-tests, and action pins (10 checks)
./scripts/local-ci.sh
./scripts/check_clean_profile.sh --check
python3 scripts/verify_vendor_integrity.py
python3 scripts/check_action_pins.py

# Track A + Track B upstream drift watch (also runs monthly via upstream-watch.yml)
python3 scripts/check_upstream_updates.py --offline --track all
python3 scripts/check_upstream_updates.py --online --track all
python3 scripts/check_upstream_updates.py --provenance

# Track A single-pack verbatim bump staging (security delta scan + broken-ref check)
python3 scripts/sync_vendor.py --list-packs
python3 scripts/sync_vendor.py --pack pstack --dry-run
# Only after inspecting dry-run output:
# python3 scripts/sync_vendor.py --pack pstack --apply --create-branch

# Offline token-cost estimate across all skills
python3 scripts/validate_skills.py --token-bill
```

- **Truthful baton & transition gates:** `handoff.py` v2 enforces one-phase-per-release (`full`), Spec-Driven (`3`/`3b`/`4`), distinct `3b` reviewer, failing-first TDD RED→GREEN (`5 → 6/7`), `prove_run.py` receipt schema, and Phase `7 → 8` `--merge-evidence` gates (`exit 3` on illegal jumps). Explicit `/sdlc-*` commands include a `Hard gate:` line requiring skill load + single-phase turn stop.
- **Upgrade backup hygiene:** `install.sh --upgrade` / `--force` prints a `mv <backup> "$TMPDIR/"` reminder inside git repos.
- **22 Track B distillations** tracked in [DISTILL_MANIFEST.json](DISTILL_MANIFEST.json).

## CI Workflows (SHA-Pinned)

| Workflow | Trigger | Purpose |
|---|---|---|
| `validate-pack.yml` | push/PR to `main`, `workflow_dispatch` | runs `./scripts/local-ci.sh` (10 checks: integrity, skills, evals, drift, offline upstream, sync/careful/handoff self-tests, pins, JSON/YAML) |
| `pr-guardrails.yml` | `pull_request` | `CODE_PROTECTED` / `TEST_DIFF` / `MANIFEST` verdicts + pin audit on workflow changes |
| `base-branch-verify.yml` | `pull_request` | PR evals vs **unmodified base-branch** `evals/` + `scripts/` (anti-weakening) |
| `safe-triage.yml` | `issues` | sanitized issue body → allowlisted labels via 2-job Safe Outputs |
| `drift-report.yml` | weekly Mon 09:00 UTC | integrity/verify drift scan → single reviewable `[drift]` issue |
| `upstream-watch.yml` | monthly schedule / `workflow_dispatch` | Track A + Track B upstream drift watch |

## Troubleshooting & Common Gotchas

- **Phase 7 flags all newly installed pack files:** Commit the pack install as its own baseline commit (`chore: install ai-sdlc-workflow-pack baseline`) right after running `install.sh`.
- **Greenfield first `package.json` fails `MANIFEST_VERDICT`:** Expected protection gate — review and explicitly approve the first manifest at Phase 7 (do not bypass `check_protected_diff.py`).
- **`check_protected_diff.py` returns `PASS` with unstaged edits:** Default checks staged (`--cached`) diffs only; stage changes first or pass `--head`.
- **Direct script execution fails with `python3` not found:** Call `python3 scripts/<name>.py ...` directly instead of `./scripts/<name>.py`.
- **`--check-upgrade` says `.sdlc-install.json` not found:** The repo was installed before Track C stamping existed — run a normal install (with `--force` if needed) once to stamp it.
- **Duplicate skills showing up in your harness:** Re-run with `--no-skills` if another tool already manages the same skills directory.
- **Non-`opencode` upgrades:** `--check-upgrade` is verified on both `opencode` and `claude`; run `--check-upgrade` first before `--upgrade` on other harnesses to verify path scoping.

## Read Next

- **[docs/USER_GUIDE.md](docs/USER_GUIDE.md)** — start here: 5-minute quick start, mental model, track decision table, end-to-end walkthrough
- **[docs/AGENT_GUIDE.md](docs/AGENT_GUIDE.md)** — AI-agent operating manual: phase contract, permission table, handoff artifacts, self-teaching footer
- **[docs/COMMAND_REFERENCE.md](docs/COMMAND_REFERENCE.md)** — all 25 `/sdlc*` + 10 `/addyosmani/*` commands and the 15-row cheat sheet
- **[docs/HARNESS_COMPATIBILITY.md](docs/HARNESS_COMPATIBILITY.md)** — 8-harness support matrix, permission parity, zero-context isolation
- [AGENTS.md](AGENTS.md) — operating contract, routing table, hard safety invariants
- [SECURITY.md](SECURITY.md) — Rule of Two, isolation, telemetry opt-out, vendored-script caution
- [docs/](docs/) — [architecture](docs/architecture.md) · [installation](docs/installation.md) · [security & permissions](docs/security-and-permissions.md) · [verification ladder](docs/verification-ladder.md) · [adoption stacks](docs/adoption-stacks.md) · [blueprint](docs/sdlc-blueprint.md)
- [templates/](templates/) — TICKET, SPEC, SPEC-DELTA, SUBAGENT_BRIEF, ADR, GLOSSARY, MERGE_EVIDENCE, RELEASE_PLAN, DRIFT_REPORT, POSTMORTEM
- [evals/](evals/) — synthetic fixtures + 30–50 historical-PR freeze template
- [VENDOR_MANIFEST.json](VENDOR_MANIFEST.json) — source repos, 40-char SHAs, SHA-256 digests (196 destination paths)
- [DISTILL_MANIFEST.json](DISTILL_MANIFEST.json) — 22 Track B concept-rewrite distillations

## License & Third-Party Notices

- Pack glue code (agents, commands, scripts, templates, checklists, docs): **[MIT License](LICENSE)** (Copyright © 2026 Vijay Chaudhari).
- Verbatim vendored upstream packs (`.agents/skills/`, `.agents/rules/`, `.opencode/commands/addyosmani/`, `vendor/`): see **[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)** and exact pinned license copies in **[LICENSES/](LICENSES/)**.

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
- [x] **Steps 34–36** — Truthful `handoff.py` v2 ledger & transition gates (`86fbc64`, `ced2ee3`), explicit-command `Hard gate:` lines, `fresh_review_required` clearing outside `3b`/`7`, public-repo MIT `LICENSE` + `LICENSES/` + `THIRD_PARTY_NOTICES.md`, device-path cleanup, and `/.egm/` gitignore
