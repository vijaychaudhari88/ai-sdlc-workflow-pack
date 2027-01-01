# Universal Numbered `/sdlc-*` Alias Slash Commands (Antigravity-First + Cross-Harness Exporter)

- **Status:** Draft v4 (post-Phase 3b `egm-resolve` — awaiting targeted verification wave & human approval before Stage 3)
- **Workflow Stage Mapping:** `Stage 0` = read-only repo inspection · `Stage 1` = Phase 3 spec draft (`docs/designs/`) · `Stage 2` = Phase 3b fresh-session Goldfish review (`docs/reviews/`) · `Stage 3` = Phase 4 plan (`plans/`) · `Stage 4` = Phase 5 TDD build · `Stage 5` = Phase 7 review & ship.
- **Target repo:** `vijaychaudhari88/ai-sdlc-workflow-pack`
- **Branch (Stage 4):** `feat/universal-sdlc-aliases`
- **Non-goals:**
  - Zero edits to vendored originals (`.agents/skills/`, `.agents/rules/`, `.opencode/commands/addyosmani/`, `vendor/`, `VENDOR_MANIFEST.json`).
  - No `aliases/` folder inside `.agents/skills/` (pack `.agents/skills/` stays pure vendored).
  - No committing `adapters/` to git.
  - No duplicate router commands (reuse the 7 existing: `/sdlc`, `/sdlc-fast`, `/sdlc-full`, `/sdlc-standard`, `/sdlc-high-assurance`, `/sdlc-help`, `/sdlc-tutor`).
  - No changes to `TMP_BASE="${TMPDIR:-/tmp}"` in `scripts/install.sh:350` (preserves POSIX fallback portability when `TMPDIR` is unset).

## 1. Problem & Goals

Users working in Antigravity and other AI coding harnesses need deterministic, numbered slash-command aliases (`/sdlc-0`, `/sdlc-0-1`, ..., `/sdlc-fb-3`) that map one-to-one to SDLC phases, sub-steps, and skill sets without skipping gates or bundling multiple phases into one turn.

Goals:
1. Author **56 canonical alias files** (`aliases/sdlc-*/ALIAS.md`) backed by a single machine-readable index (`aliases/manifest.json`).
2. Add a data-driven harness registry (`data/harnesses.json`) covering **9 first-class targets + `universal`** (`antigravity`, `opencode`, `claude`, `codex`, `cursor`, `windsurf`/`devin`, `copilot`, `gemini`, `dsh`, `universal`) plus declarative on-demand community rows marked `"confidence": "best-effort"` (excluded from `--harness all`, sharing generic emitters with zero custom per-harness code forks).
3. Make **Antigravity** emit `.agents/skills/sdlc-*/SKILL.md` (7 router + 56 alias = `63` in `full`; `4` in `slim`) and `.agents/agents/{sdlc,egm}-*.md` (17 agents reusing copied `vendor/agents/egm/*.md` personas) by default, inject `disable-slash-command: true` into target copies of the **113 non-entry vendored skills** **only on solo `--harness antigravity`** (default OFF on multi-harness `AGENTS_SKILLS_HARNESSES` installs), and gate legacy `.agents/workflows/sdlc-*.md` behind `--antigravity-legacy-workflows`.
4. Separate **menu clutter control** (`disable-slash-command: true`) from **context budget control** (`--skill-tier core|standard` + `<= 100`-char alias descriptions), and emit a warning when `--harness antigravity` runs with default `--preset full`.
5. Extend `scripts/export_harnesses.py`, `scripts/install.sh`, `scripts/handoff.py` (with generated `ALIAS_PROGRESSION` markers synced from `aliases/manifest.json`), `scripts/validate_skills.py`, `scripts/check_clean_profile.sh`, `scripts/local-ci.sh`, and docs while staying inside strict line caps and vendor-integrity checks.

## 2. Stress-Test Risks & Counter-Arguments

| Risk / Counter-Argument | Why It Matters | Mitigation |
|---|---|---|
| **Antigravity 20k budget vs `/` menu clutter** | `disable-slash-command: true` hides entries from the `/` slash menu only; it does **not** remove skill descriptions from model preload context. Shipping 113 vendored skills + 63 router/alias skills with `--preset full` can exceed the 20,000-token customization budget. | Treat separately: (1) `disable-slash-command: true` reduces `/` menu clutter; (2) `--skill-tier core|standard` + `<= 100`-char alias descriptions reduces context budget. `install.sh` and docs warn when `--harness antigravity` runs with `--preset full` (`--skill-tier full`). |
| **Shared `.agents/skills/` mutation in multi-harness installs** | Injecting `disable-slash-command: true` into shared `.agents/skills/<vendored>/SKILL.md` affects co-installed `AGENTS_SKILLS_HARNESSES` targets (`codex`, `cursor`, `dsh`, `gemini`, `windsurf`, `copilot`, `universal`). | **Default ON only for solo `--harness antigravity`**, **default OFF when `>1` `AGENTS_SKILLS_HARNESSES` target is selected**. Explicit `--antigravity-hide-vendored-slash` opts back in on multi-harness; `--no-antigravity-hide-vendored-slash` opts out on solo Antigravity. Emit strict YAML boolean `true` (required by `dsh`). Compute `.sdlc-install.json` v2 `managed_hashes` **post-injection**. |
| **`--force` + `--no-skills` wiping foreign skills** | Keeping `.agents/skills` in `managed_for()` under `--no-skills` causes `install.sh:984` to run `rm -rf "$d"` on `--force`, while `install.sh:1337` currently skips restoring non-colliding foreign skills when `NO_SKILLS=1`. | Remove the `[ "$NO_SKILLS" -eq 0 ]` guard on foreign-skill restoration in `scripts/install.sh:1337`. Restore non-colliding entries whenever backup and destination exist across `.agents/skills`, `.claude/skills`, and `.cursor/skills`. |
| **Standalone `--harness opencode` fast-path bypass** | In `scripts/install.sh:757-760`, standalone OpenCode leaves `EXPORT_PY=0` and copies only the 25 canonical `.opencode/commands/sdlc*.md` files (`:1030-1060`). | Set `NEED_PY=1; EXPORT_PY=1` for `opencode` (failing clearly if `python3` is missing and aliases need compilation) so standalone OpenCode emits all **`81`** `/sdlc*` commands (`25` + `56`). |
| **Claude `--link-skills` vs compiled skills** | `scripts/install.sh:1061-1077` symlinks `.claude/skills -> ../.agents/skills`, which collides with compiled Claude router/alias `SKILL.md` outputs (and Antigravity's hide-vendored-slash pass when co-installed). | When `--link-skills` is combined with `claude`: emit compiled router/alias `SKILL.md` files once into `.agents/skills/` (skip duplicate `.claude/skills/` copy before symlinking), and warn if `antigravity` is co-installed with `--antigravity-hide-vendored-slash`. |
| **Canonical `ALIAS.md` vs harness-specific frontmatter** | Adding `disable-slash-command`, `agent`, or `mode: agent` to canonical sources breaks `agentskills.io` portability. | Canonical `aliases/sdlc-*/ALIAS.md` uses only the 5 portable keys from the 6-field `agentskills.io` allowlist minus `license`: `name` (required), `description` (required, `<= 100` chars), and optional `compatibility`, `metadata`, `allowed-tools`. Exporter injects harness-specific keys only in generated outputs. Never set `disable-model-invocation: true` on Antigravity alias/router `SKILL.md` exports. |
| **Antigravity `egm-*` persona availability under `--no-vendor`** | Exported `.agents/agents/egm-*.md` wrappers reference `vendor/agents/egm/*.md` (total ~35 KB across 6 personas). Inlining duplicates ~35 KB and leaves stale pointer lines. | **Reuse** the 6 copied `vendor/agents/egm/*.md` files (do **not** inline). `scripts/install.sh:1080-1086` already copies those 6 runtime-required files when `HAS_CLI=1` even under `--no-vendor` / `--preset recommended`; ensure `antigravity` always sets `HAS_CLI=1` so those 6 files are always present. |
| **`handoff.py` inside target repos & intra-phase `3b`/`7` clobbering** | `aliases/` is excluded from target installs, so runtime reads of `aliases/manifest.json` fail in target repos. In addition, `handoff.py:1067-1071` (`cmd_next()`) overwrites any `next_command` not equal to `/sdlc-design-review` or `/sdlc-review`, `COMMAND_TO_PHASE` (`:906-925`, `:1059`) defaults unknown numbered aliases to `"1"`, and `cmd_release()` assumes base phase slots (`"3b"`, `"7"`). | Embed generated constant `ALIAS_PROGRESSION` between `# BEGIN GENERATED ALIAS_PROGRESSION` and `# END GENERATED ALIAS_PROGRESSION` markers inside `scripts/handoff.py` (auto-generated from `aliases/manifest.json`; parity-checked in `scripts/validate_skills.py`). Extend `COMMAND_TO_PHASE` with all 56 alias IDs, allow intra-phase aliases matching `phase_key` in `cmd_next()`, and normalize alias tokens (`3b-1` -> `3b`) before `review_completed` / phase-exit checks in `cmd_release()`. |
| **Pack repo `check_clean_profile.sh` vs exported OpenCode tree** | Compiled aliases do not live in the pack repo's `.opencode/commands/` (stays at `25`). `/api/command` returns only those `25`. | Keep `assert len(sdlc_cmds) == 25` against `/api/command` in `scripts/check_clean_profile.sh:59`, and add `assert len(aliases) == 56` reading `$ROOT/aliases/manifest.json`. Assert `81` OpenCode `/sdlc*` commands on an exported `$TMPDIR` tree in `export_harnesses.py --self-test`. |
| **`BANG_BLOCK` regex mismatch** | `export_harnesses.py:22` uses `r"(?m)^\s*!\s*\S"` (flags Markdown images `![alt](url)` or `!important`), while `validate_skills.py:138` uses `r"!\s*`"` (matches `!` shell-execution blocks). | Standardize `BANG_BLOCK` in `export_harnesses.py` to match shell-execution blocks (`r"!\s*`"` or `r"(?m)^\s*!\s*`"` — excluding `![` Markdown images) so generated files do not hit false positives. |
| **Community harness path drift** | Unverified tool paths in `data/harnesses.json` may drift. | Mark `additional` rows `"confidence": "best-effort"`, share generic emitters (zero per-harness code forks), exclude from `--harness all`, and label clearly in `docs/HARNESS_COMPATIBILITY.md`. |
| **Symlink / temp-dir safety & leak prevention** | `install.sh` and `handoff.py` enforce `check_no_symlink` / `O_NOFOLLOW`. | Preserve all existing guards. Exclude `aliases/`, `data/harnesses.json`, and maintainer-only files (`VENDOR_MANIFEST.json`, `DISTILL_MANIFEST.json`, `scripts/sync_vendor.py`, `scripts/check_upstream_updates.py`, `docs/DISTILLATION_GUIDE.md`) from target installs. |

## 3. Architecture & File Schemas

### 3.1 Canonical Alias Source (`aliases/sdlc-*/ALIAS.md` + `aliases/manifest.json`)
- **Directory layout:** `aliases/sdlc-*/ALIAS.md` (56 files, 1-level nesting under `aliases/`).
- **Size caps:** Each `ALIAS.md` `<= 2.5 KB`; compiled alias and workflow outputs `<= 12,000` chars.
- **Frontmatter (5-field portable `agentskills.io` allowlist; `license` omitted):**
  - Required: `name` (matches folder name, lowercase alphanumeric + single hyphens, `<= 64` chars), `description` (`<= 100` chars so `validate_skills.py` `desc_gt_500` stays at `2`).
  - Optional: `compatibility`, `metadata`, `allowed-tools`.
  - Zero `!` shell-execution blocks; `$ARGUMENTS` only (never `$0` or `$1`).
- **5-part anti-skip contract in every `ALIAS.md` body:**
  1. **Pre-flight & Baton Lock:** Read mapped owned `SKILL.md` file(s) completely, print exact paths read, and check/claim `.sdlc-state/<branch>.json` via `python3 scripts/handoff.py`.
  2. **Single-Step Scope:** Execute only that alias's mapped skill(s) and owner role. Never bundle other phases or invoke `using-superpowers`, `brainstorming`, `poteto-mode`, or `using-agent-skills`.
  3. **Deterministic Gate:** Run the mapped gate script(s) when applicable (`scripts/sanitize_untrusted.py`, `scripts/prove_run.py --receipt "$TMPDIR/..."`, `scripts/check_protected_diff.py`, `scripts/check_verify_drift.py`, or read-only `egm-*` waves of 2 with zero leading hints in Phase 3b).
  4. **Hard Exit Rule:** Verify `required_artifact` exists on disk and run/print `handoff.py release --next <next-alias>` (read-only roles print inline).
  5. **Mandatory Next-Alias Footer:** `Progress`, `Done`, `Read`, `Gate`, `Next` (Codex `$<alias>`, Devin `@<alias>`, fallback `"run skill <alias>"`), `Optional: /sdlc-tutor <phase>`.

- **`aliases/manifest.json` field contract & branching rule:**
  ```json
  {
    "schema_version": 1,
    "alias_pattern": "sdlc-<phase>-<step>",
    "reused_router_commands": [
      "sdlc", "sdlc-fast", "sdlc-full", "sdlc-standard",
      "sdlc-high-assurance", "sdlc-help", "sdlc-tutor"
    ],
    "aliases": [
      {
        "id": "sdlc-3b-1",
        "phase": "3b",
        "owner_agent": "sdlc-architect",
        "skills": ["egm-review"],
        "gate_scripts": [],
        "required_artifact": null,
        "subagent_wave": 1,
        "max_parallel": 2,
        "fresh_session": true,
        "human_gate": null,
        "next_full": "sdlc-3b-2",
        "next_fast": null,
        "next_on_fail": null,
        "optional_next": [],
        "is_wrapper": false,
        "is_optional": false,
        "legacy_command": "/sdlc-design-review"
      }
    ]
  }
  ```
  - `id`: unique string matching folder `aliases/<id>/ALIAS.md`.
  - `phase`: enum `"0" | "1" | "2" | "3" | "3b" | "4" | "5" | "6" | "7" | "8" | "9" | "fb"`.
  - `owner_agent`: string matching an existing `.opencode/agents/sdlc-*.md` stem.
  - `skills`: non-empty list of skill IDs verified in `.agents/skills/` or `.opencode/skills/`.
  - `gate_scripts`: list of repo-relative script paths (empty list allowed).
  - `required_artifact`: string path/pattern or `null`.
  - `subagent_wave`: `1 | 2 | 3 | null`.
  - `max_parallel`: `2 | null`.
  - `fresh_session`, `is_wrapper`, `is_optional`: strict booleans.
  - `human_gate`: string role label or `null`.
  - `next_full`, `next_fast`, `next_on_fail`: single alias ID string, `"done"` (terminal, e.g., `sdlc-8-1` on Fast), or `null`.
  - `optional_next`: list of optional alias ID strings (e.g., `["sdlc-1-4", "sdlc-2"]`, `["sdlc-3-3", "sdlc-3-4"]`, `["sdlc-7b", "sdlc-7-3"]`). Multi-branch `"or"` prose lives in `ALIAS.md` body while primary linear progression lives in `next_full` / `next_fast`.
  - `legacy_command`: string starting with `/` or `null`.

### 3.2 Complete 56-Alias Inventory (All 56 Skills Verified on Disk)

All 56 unique skill names exist across `.agents/skills/` (113 vendored) and `.opencode/skills/` (1: `sdlc-auto-route`).
**Count:** `11` multi-step phase wrappers (`sdlc-0`, `sdlc-1`, `sdlc-3`, `sdlc-3b`, `sdlc-4`, `sdlc-5`, `sdlc-6`, `sdlc-7`, `sdlc-8`, `sdlc-9`, `sdlc-fb`) + `1` single-step phase (`sdlc-2`) + `44` sub-step/variant aliases = **56 total**.

Abbreviations: **HA** = High-Assurance track · **PO** = Product owner · **Rung 1** = read-only autonomy level (no edits/mutating shell). Constraints in parentheses marked *(skill)* summarize the mapped `SKILL.md`; *(alias)* are pack-level anti-skip rules encoded in `ALIAS.md`.

| Group | Count | IDs |
|---|---|---|
| Phases 0–3b | 21 | `sdlc-0`, `sdlc-0-1`, `sdlc-0-2`, `sdlc-0-3`, `sdlc-0-4`, `sdlc-1`, `sdlc-1-1`, `sdlc-1-2`, `sdlc-1-3`, `sdlc-1-4`, `sdlc-2`, `sdlc-3`, `sdlc-3-1`, `sdlc-3-2`, `sdlc-3-3`, `sdlc-3-4`, `sdlc-3b`, `sdlc-3b-1`, `sdlc-3b-2`, `sdlc-3b-3`, `sdlc-3b-4` |
| Phases 4–6e | 19 | `sdlc-4`, `sdlc-4-1`, `sdlc-4-2`, `sdlc-4-3`, `sdlc-5`, `sdlc-5-1`, `sdlc-5-2`, `sdlc-5-3`, `sdlc-5-4`, `sdlc-5-5`, `sdlc-5-6`, `sdlc-6`, `sdlc-6-1`, `sdlc-6-2`, `sdlc-6-3`, `sdlc-6b`, `sdlc-6c`, `sdlc-6d`, `sdlc-6e` |
| Phases 7–9 & Feedback | 16 | `sdlc-7`, `sdlc-7-1`, `sdlc-7-2`, `sdlc-7-3`, `sdlc-7b`, `sdlc-8`, `sdlc-8-1`, `sdlc-8-2`, `sdlc-8-3`, `sdlc-9`, `sdlc-9-1`, `sdlc-9-2`, `sdlc-fb`, `sdlc-fb-1`, `sdlc-fb-2`, `sdlc-fb-3` |

- **Phase 0 (`sdlc-foundation`):** `sdlc-0` (wrapper -> `sdlc-0-1`) · `sdlc-0-1` (`egm-bootstrap` *(skill: `>15` dir safety gate, chunked `files_read`, Step 5.4/5.5 checks)* -> `sdlc-0-2`) · `sdlc-0-2` (`setup-matt-pocock-skills` -> `sdlc-0-3`) · `sdlc-0-3` (`constraint-driven-development` -> `sdlc-0-4`) · `sdlc-0-4` (`no-prose`, `karpathy-guidelines`, Human Gate: Maintainer/Tech lead -> `sdlc-1-1`).
- **Phase 1 (`sdlc-triage`):** `sdlc-1` (wrapper -> `sdlc-1-1`) · `sdlc-1-1` (`triage` + `scripts/sanitize_untrusted.py` -> Full: `sdlc-1-2` / Fast: `sdlc-5-1` after PO approval) · `sdlc-1-2` (`research` *(alias: read ALL listed PRD specs + primary sources)* -> `sdlc-1-3`) · `sdlc-1-3` (`grill-me`, `grilling`, `to-questionnaire`, Human Gate: PO -> `sdlc-3-1`; `optional_next: ["sdlc-1-4", "sdlc-2"]`) · `sdlc-1-4` (opt: `wayfinder`, Human Gate: PO -> `sdlc-3-1`).
- **Phase 2 (`sdlc-spike`):** `sdlc-2` (opt, `is_wrapper: false`: `prototype`, `grill-me` on disposable `spike/*` branch, Human Gate: Yes/No -> `sdlc-3-1`).
- **Phase 3 (`sdlc-architect`):** `sdlc-3` (wrapper -> `sdlc-3-1`) · `sdlc-3-1` (`grill-with-docs`, `domain-modeling` -> `sdlc-3-2`) · `sdlc-3-2` (`egm-draft` -> `docs/designs/<feature>.md` or `SPEC-DELTA.md` + threat model, Human Gate: Tech lead -> fresh `sdlc-3b-1`; `optional_next: ["sdlc-3-3", "sdlc-3-4"]`) · `sdlc-3-3` (opt/HA: `architect`, `arena`, `how`, `why` -> `sdlc-3b-1`; `optional_next: ["sdlc-3-4"]`) · `sdlc-3-4` (opt/HA: `statechart`, Human Gate: Tech lead -> fresh `sdlc-3b-1`).
- **Phase 3b (`sdlc-architect`, fresh session):** `sdlc-3b` (wrapper + `scripts/check_clean_profile.sh` -> `sdlc-3b-1`) · `sdlc-3b-1` (`egm-review` Wave 1: `egm-design` + `egm-zoom-out`, `subagent_wave: 1`, `max_parallel: 2`, zero leading hints -> `sdlc-3b-2`) · `sdlc-3b-2` (`egm-review` Wave 2: `egm-codebase-details` + `egm-comprehension`, `subagent_wave: 2`, `max_parallel: 2` -> `sdlc-3b-3`) · `sdlc-3b-3` (`egm-review` Wave 3: `egm-inventive-catalyst` + `egm-synthesizer`, `subagent_wave: 3`, `max_parallel: 2` -> `sdlc-3b-4`) · `sdlc-3b-4` (`egm-resolve`, `egm-review-loop` *(alias: numeric-drift audit)* -> `docs/reviews/<step>-design-review-3b.md`, Human Gate: Tech lead -> `sdlc-4-1`).
- **Phase 4 (`sdlc-planner`):** `sdlc-4` (wrapper -> `sdlc-4-1`) · `sdlc-4-1` (`writing-plans` -> `plans/<step>.md` -> `sdlc-4-2`) · `sdlc-4-2` (`to-tickets` -> `feature_list.json` -> `sdlc-4-3`) · `sdlc-4-3` (`handoff` + `scripts/handoff.py`, Human Gate: Dev/Tech lead -> `sdlc-5-1`).
- **Phase 5 (`sdlc-coding`):** `sdlc-5` (wrapper -> `sdlc-5-1`) · `sdlc-5-1` (`using-git-worktrees` -> Full: `sdlc-5-3` / Fast: `sdlc-5-2`; `optional_next: ["sdlc-5-3"]`) · `sdlc-5-2` (Fast: `egm-lite` `<= 50` lines -> `sdlc-5-3`) · `sdlc-5-3` (`test-driven-development`, `executing-plans`, `subagent-driven-development` *(alias: human-orchestrated if coding agent denies `subagent`)*, `dispatching-parallel-agents`, `max_parallel: 2` -> `sdlc-5-5`, `next_on_fail: "sdlc-5-4"`) · `sdlc-5-4` (`systematic-debugging`, retry cap `1` Fast / `2` Full -> `sdlc-5-5`) · `sdlc-5-5` (`verification-before-completion` + `scripts/prove_run.py` receipt in `$TMPDIR` -> Full: `sdlc-5-6` / Fast: `sdlc-6-1`) · `sdlc-5-6` (`finishing-a-development-branch` -> `sdlc-6-1`).
- **Phase 6 (`sdlc-qa`):** `sdlc-6` (wrapper -> `sdlc-6-1`) · `sdlc-6-1` (`verification-before-completion`, project `verify-<app>`, `scripts/prove_run.py`, `scripts/check_protected_diff.py` -> Full: `sdlc-6-2` / Fast: fresh `sdlc-7-1`; `optional_next: ["sdlc-6-3", "sdlc-7-1"]`) · `sdlc-6-2` (opt: `benchmark-checklist` -> fresh `sdlc-7-1`) · `sdlc-6-3` (opt: `statechart` -> fresh `sdlc-7-1`) · `sdlc-6b` (`create-verification-skill`, legacy `/sdlc-verify-create` -> `sdlc-6-1`) · `sdlc-6c` (`maintain-verification-skill` + `scripts/check_verify_drift.py`, legacy `/sdlc-verify-maintain` -> `sdlc-6-1`) · `sdlc-6d` (HA: `create-formal-verification-skill`, `statechart`, legacy `/sdlc-formal-create` -> `sdlc-6-1`) · `sdlc-6e` (HA: `maintain-formal-verification-skill`, legacy `/sdlc-formal-maintain` -> `sdlc-6-1`).
- **Phase 7 (`sdlc-review`, fresh session):** `sdlc-7` (wrapper, `author != approver` -> `sdlc-7-1`) · `sdlc-7-1` (`requesting-code-review`, `interrogate` -> `sdlc-7-2`) · `sdlc-7-2` (`show-me-your-work`, `unslop`, `technical-writing`, checklist `docs/checklists/review-lean.md` -> `MERGE_EVIDENCE.md`, Human Gate: Engineer -> `sdlc-8-1`; `optional_next: ["sdlc-7b", "sdlc-7-3"]`) · `sdlc-7-3` (`receiving-code-review`, Rung 1 triage -> `sdlc-8-1`, `next_on_fail: "sdlc-5-4"`) · `sdlc-7b` (HA: `blast-radius`, `arena`, `how`, `why`, `unslop`, legacy `/sdlc-blast-radius` -> `sdlc-8-1`).
- **Phase 8 (`sdlc-release`):** `sdlc-8` (wrapper -> `sdlc-8-1`) · `sdlc-8-1` (`shipping-and-launch` -> `releases/*.md`, Human Gate: Release manager -> Full: `sdlc-8-2` / Fast: `"done"`) · `sdlc-8-2` (`ci-cd-and-automation`, Human Gate: Release manager -> `sdlc-9-1`; `optional_next: ["sdlc-8-3"]`) · `sdlc-8-3` (opt: `deprecation-and-migration`, Human Gate: Release manager -> `sdlc-9-1`).
- **Phase 9 (`sdlc-sre`, Rung 1 read-only):** `sdlc-9` (wrapper -> `sdlc-9-1`) · `sdlc-9-1` (`observability-and-instrumentation` -> `sdlc-9-2`) · `sdlc-9-2` (`why`, Rung 1 read-only, Human Gate: On-call engineer -> `sdlc-fb-1`).
- **Feedback (`sdlc-triage`):** `sdlc-fb` (wrapper, legacy `/sdlc-feedback` -> `sdlc-fb-1`) · `sdlc-fb-1` (`egm-drift-report` -> `sdlc-fb-2`) · `sdlc-fb-2` (`correct`, `reflect` -> `sdlc-fb-3`) · `sdlc-fb-3` (`improve-codebase-architecture`, `retro`, Human Gate: PO -> `sdlc-1-1`).

### 3.3 Data-Driven Harness Registry (`data/harnesses.json`) & Emission Matrix

Required keys per entry: `skills_dir`, `commands_dir`, `command_format` (`skill | markdown | toml | prompt-md | none`), `arg_placeholder`, `invocation_prefix`, `legacy_commands_dir`, `legacy_max_chars`, `confidence` (`verified | best-effort`), `notes`.
`aliases`: `{"devin": "windsurf"}` (Devin Desktop shares Windsurf's `.agents/skills/` and `.windsurf/workflows/` layout).

| Harness | `command_format` | `skills_dir` | `commands_dir` | `full` count | `slim` count | `invocation_prefix` |
| --- | --- | --- | --- | --- | --- | --- |
| `antigravity` | `skill` | `.agents/skills` | `null` *(legacy: `.agents/workflows`)* | `63` (7 router + 56 alias `SKILL.md`) | `4` | `/` |
| `opencode` | `markdown` | `.agents/skills` | `.opencode/commands` | `81` (25 existing + 56 alias) | `4` | `/` |
| `claude` | `skill` | `.claude/skills` | `null` *(legacy: `.claude/commands`)* | `63` (7 router + 56 alias `SKILL.md`) | `4` | `/` |
| `codex` | `skill` | `.agents/skills` | `null` *(no `~/.codex/prompts/`)* | `63` (7 router + 56 alias `SKILL.md`) | `4` | `$` |
| `cursor` | `skill` | `.cursor/skills` | `null` *(legacy: `.cursor/commands`)* | `63` (7 router + 56 alias `SKILL.md`) | `4` | `/` |
| `windsurf` *(alias `devin`)* | `skill` | `.agents/skills` | `null` *(legacy: `.windsurf/workflows`)* | `63` (7 router + 56 alias `SKILL.md`) | `4` | `@` |
| `copilot` | `prompt-md` | `.github/skills` | `.github/prompts` | `63` prompts + `63` skills | `4` | `/` |
| `gemini` | `toml` | `.agents/skills` | `.gemini/commands` | `63` `.toml` + `63` skills | `4` | `/` |
| `dsh` | `skill` | `.agents/skills` | `null` | `63` (7 router + 56 alias `SKILL.md`) | `4` | `/` |
| `universal` | `skill` | `.agents/skills` | `null` | `63` (7 router + 56 alias `SKILL.md`) | `4` | `/` *(fallback: `"run skill <id>"`)* |

- **Fate of the 18 non-router OpenCode commands** (e.g., `/sdlc-plan`, `/sdlc-build`, `/sdlc-design-review`): kept in **OpenCode only** (`25 + 56 = 81`); **not** duplicated as `SKILL.md` files on skill-format harnesses (their `legacy_command` pointers remain inside `aliases/manifest.json`).
- **`additional` (`confidence: "best-effort"`, declarative rows only, excluded from `--harness all`, shared generic emitters):** `cline`, `roo`, `kilo`, `kiro`, `pi`, `omp`, `continue`, `amazonq`, `augment`, `factory`, `junie`, `qwen`, `crush`, `codebuddy`, `qoder`, `lingma`, `costrict`, `iflow`, `ibmbob`, `commandcode`, `sourcecraft`, plus skills-only targets (`hermes`, `kimi`, `vibe`, `rovodev`, `forge`, `minimax`, `codearts`). `cline` keeps `skills_dir: ".agents/skills"` with `"best-effort"` note aligned to `docs/HARNESS_COMPATIBILITY.md`.

### 3.4 Exporter Changes (`scripts/export_harnesses.py`)
- Load `aliases/manifest.json`, `aliases/sdlc-*/ALIAS.md`, and `data/harnesses.json`.
- **Non-entry vendored skills:** the **113 vendored skills** mirrored from pack `.agents/skills/`. Pack entry skill `sdlc-auto-route` (mirrored to `.agents/skills/sdlc-auto-route/`), the **7 router `SKILL.md` files**, and the **56 alias `SKILL.md` files** are **never** marked `disable-slash-command: true` or `disable-model-invocation: true`.
- **Antigravity `.agents/agents/`:** Emit all 17 agents (`11` `sdlc-*.md` + `6` `egm-*.md`) with `subagent: true`, `mainAgent: false` (Antigravity custom-agent frontmatter: callable as subagent, not selectable as top-level main agent), and least-privilege tool/skill/sandbox notes. **Reuse** `vendor/agents/egm/*.md` (do **not** inline ~35 KB). Preserve `.opencode/agents/egm-synthesizer.md:30` verbatim:
  > `**Inline-return override:** despite any file-write instruction in synthesizer.md, return the full report inline in your reply for the caller to save.`
- **Codex `agents/openai.yaml`:** Optional sidecar behind `--codex-openai-yaml` (default off) writing `interface: { display_name, short_description }` and `policy: { allow_implicit_invocation: false }`.
- **CLI flags:**
  - `--include-skills` (existing `export_harnesses.py:375`, default off; omitting it corresponds to `install.sh --no-skills` — skips the 113 vendored skills and `sdlc-auto-route` mirror while **still emitting** compiled router + alias `SKILL.md` / command files).
  - `--antigravity-legacy-workflows` (default off)
  - `--no-antigravity-agents` (default off)
  - `--antigravity-hide-vendored-slash` / `--no-antigravity-hide-vendored-slash` (default **ON** for solo `antigravity`, **OFF** when `>1` `AGENTS_SKILLS_HARNESSES` target is selected; strict YAML boolean `true`)
  - `--include-legacy-commands` (optional for `claude`, `cursor`, `windsurf`)
  - `--aliases-in-slim` (optional: include 56 aliases alongside 4 `SLIM_COMMAND_STEMS` in `slim` view)
  - `--codex-openai-yaml` (optional)
  - `--sync-handoff` (regenerates the `# BEGIN/END GENERATED ALIAS_PROGRESSION` block in `scripts/handoff.py` from `aliases/manifest.json`)
  - `--self-test` (isolated `$TMPDIR` tests covering all 10 `first_class` targets + `cline`/`roo`, asserting `81` OpenCode commands in full view, `63` skill-harness `SKILL.md` in full view, `4` in slim view, strict YAML booleans, TOML via `tomllib`)
- **Validation:** `tomllib` for `.toml`, YAML frontmatter (strict booleans for `dsh`), reconciled `BANG_BLOCK` regex (flags `!` shell-execution blocks, ignores Markdown images `![alt](url)`), `<= 12,000` chars per compiled alias/workflow output, 5-field `agentskills.io` allowlist (`license` omitted) + `description <= 100` chars on canonical `ALIAS.md`.

### 3.5 Installer Changes (`scripts/install.sh`)
Explicitly update all 6 coupled blocks in `scripts/install.sh`:
1. **`CLI_ALL_HARNESSES` (`:45`) & `parse_harnesses()` (`:296-328`):** accept `--harness devin` (canonicalized to `"windsurf"` in `.sdlc-install.json` v2), any ID in `data/harnesses.json`, and comma-separated lists.
2. **Standalone `opencode` routing (`:684-687, 757-760, 1030-1060`):** set `NEED_PY=1; EXPORT_PY=1` for `opencode` (with clear error if `python3` is missing and aliases need compilation) so standalone OpenCode emits all `81` `/sdlc*` commands. Also ensure `antigravity` sets `HAS_CLI=1` so the 6 runtime-required `vendor/agents/egm/*.md` files are always copied even under `--no-vendor` / `--preset recommended` (`:1080-1086`).
3. **`managed_for()` (`:815-846`) & `paths_for_harness()` (`:1236-1269`):** keep in lockstep (or derive both from one shared list). For `antigravity`, cover `.agents/rules`, `.agents/skills` (kept managed whenever router/alias `SKILL.md` files are emitted even with `--no-skills`), `.agents/agents` (unless `--no-antigravity-agents`), and `.agents/workflows` (only when `--antigravity-legacy-workflows`). Apply same rule to `.claude/skills` / `.cursor/skills`.
4. **Foreign-skill restoration (`:1337`):** remove the `[ "$NO_SKILLS" -eq 0 ]` guard so `--force --no-skills` restores non-colliding foreign skills whenever backup + destination exist across `.agents/skills`, `.claude/skills`, and `.cursor/skills`.
5. **Claude `--link-skills` (`:1061-1077`):** emit compiled router/alias `SKILL.md` files once into `.agents/skills/` (skip duplicate `.claude/skills/` copy before symlinking), and warn when co-installed with `antigravity` + `--antigravity-hide-vendored-slash`.
6. **Upgrade resolver (`:354-475`), `updated_stamp` (`:627-652`), & `--local-exclude` (`:1143-1163`):** pass through new flags, persist `alias_count`, `antigravity_legacy_workflows`, `antigravity_agents`, `antigravity_hide_vendored_slash`, `aliases_in_slim`, `include_legacy_commands`, `codex_openai_yaml` in `.sdlc-install.json` v2 with safe v1/pre-alias defaults, compute `managed_hashes` **post-injection**, and keep `--local-exclude` aligned with harness dot-dirs.
- **Warnings:** warn on `--harness antigravity` with `--preset full` (20k budget vs menu clutter; recommend `--skill-tier core|standard`). Warn on multi-harness `--antigravity-hide-vendored-slash`.
- **Exclusions:** never copy `aliases/`, `data/harnesses.json`, or maintainer-only files into target repos. Preserve `PRESET_DISPLAY` (human-readable preset summary), `check_no_symlink` / `O_NOFOLLOW`, and `SCRIPT_FILES`.

### 3.6 Baton, Validators & Docs
- **`scripts/handoff.py`:**
  - Constant `ALIAS_PROGRESSION` dict mapping `id -> (phase, next_full, next_fast)` between `# BEGIN GENERATED ALIAS_PROGRESSION` and `# END GENERATED ALIAS_PROGRESSION` markers (generated by `export_harnesses.py --sync-handoff` from `aliases/manifest.json`).
  - Extend `COMMAND_TO_PHASE` (`:906-925`) with all 56 alias IDs so unknown numbered aliases never default to `"1"` (`:1059`).
  - Update `cmd_next()` (`:1067-1071`) to allow valid intra-phase aliases matching `phase_key` (e.g., `/sdlc-3b-2`, `/sdlc-7-2`) instead of forcing overwrite to `/sdlc-design-review` or `/sdlc-review`.
  - Normalize alias tokens (`3b-1` -> `3b`) before `review_completed` / phase-exit checks in `cmd_release()`.
  - `release --next` accepts alias IDs (with or without `/`), emits exact next `/sdlc-*` alias (plus Codex `$<alias>`, Devin `@<alias>`, fallback text), keeps all existing baton guards, and adds `3b-1 -> 3b-2` and `7-1 -> 7-2` tests to `--self-test`.
- **`.opencode/skills/sdlc-auto-route/SKILL.md`:** Add numbered `/sdlc-<phase>[-<step>]` pattern to Section 1 Immediate Yield (`< 120` lines; currently 58).
- **`AGENTS.md`:** Add `<= 2` lines referencing numbered `/sdlc-*` aliases and `aliases/manifest.json` (`<= 145` lines; currently 129).
- **`scripts/validate_skills.py`:** Validate `aliases/manifest.json` (56 unique IDs, all skills & `owner_agent` exist, all `next_*`/`optional_next` resolve, strict types), all 56 `ALIAS.md` files (zero `!` shell blocks, `<= 2.5 KB`, 5-field allowlist omitting `license`, `description <= 100` chars so `desc_gt_500` stays at `2`), `data/harnesses.json`, and **exact parity** between `ALIAS_PROGRESSION` in `scripts/handoff.py` and `aliases/manifest.json`.
- **`scripts/check_clean_profile.sh`:** Keep `assert len(sdlc_cmds) == 25` against `/api/command` and add `assert len(aliases) == 56` reading `$ROOT/aliases/manifest.json`.
- **`scripts/local-ci.sh`:** Add `run "export_harnesses.py --self-test" "$PY" scripts/export_harnesses.py --self-test`.
- **Docs:** `docs/COMMAND_REFERENCE.md` (fix duplicate `/sdlc-fast` rows at lines `10` and `13`, document all 81 `/sdlc*` commands), `docs/HARNESS_COMPATIBILITY.md` (full market matrix, 20k budget vs menu clutter, active-doc indexing & `agentScript` quota notes, shared `.agents/skills/` default OFF in multi-harness, Antigravity/Devin/Cursor/Claude/Codex/Gemini notes), `docs/USER_GUIDE.md`, `README.md`.

### 3.7 Glossary of Pack Terms
- `--skill-tier core|standard|full`: subsets of the 113 vendored skills defined in `profiles/skill-tiers.json` (`core` = minimal, `standard` = profile-extended, `full` = all 113).
- `desc_gt_500`: `validate_skills.py` counter of skills whose `description` exceeds 500 chars (baseline `2`).
- `AGENTS_SKILLS_HARNESSES`: the 8 harnesses sharing `.agents/skills/` (`universal`, `dsh`, `antigravity`, `codex`, `cursor`, `copilot`, `gemini`, `windsurf`).
- `SLIM_COMMAND_STEMS`: `{"sdlc", "sdlc-fast", "sdlc-full", "sdlc-tutor"}` (`export_harnesses.py:36`).
- `PRESET_DISPLAY`: human-readable preset label printed by `install.sh`.
- `check_no_symlink`: POSIX helper in `install.sh` rejecting symlink destinations (paired with `O_NOFOLLOW` in Python writers).
- `verify_vendor_integrity.py` (`196/196`): checks 196 vendored file paths across 178 manifest entries in `VENDOR_MANIFEST.json`.
- `agentScript` quota / active-doc indexing: Antigravity IDE notes — custom `.agents/agents/*` calls count against `/usage`, and opening an active workspace document may be needed for initial skill indexing.

## Detailed Implementation Plan

### Files to Create
- `aliases/manifest.json` — machine-readable index of all 56 aliases.
- `aliases/sdlc-*/ALIAS.md` (56 files) — compact canonical alias definitions (`<= 2.5 KB`, `description <= 100` chars, 5-part anti-skip contract, 5-field frontmatter omitting `license`).
- `data/harnesses.json` — schema-validated registry of 9 first-class + `universal` + declarative `additional` (`best-effort`) targets.
- `plans/universal-alias-slash-commands.md` — Stage 3 bite-sized task plan.

### Files to Modify
- `scripts/export_harnesses.py` — alias + 7 router compilation, Antigravity primary skills/agents (reusing `vendor/agents/egm/*.md` + `egm-synthesizer.md:30` override), solo-default `disable-slash-command: true`, reconciled `BANG_BLOCK`, `--sync-handoff`, new flags, `--self-test`.
- `scripts/install.sh` — all 6 blocks listed in §3.5 (`CLI_ALL_HARNESSES`/`parse_harnesses`, standalone `opencode` `EXPORT_PY=1`, `managed_for` + `paths_for_harness`, `--force --no-skills` restore fix, Claude `--link-skills`, upgrade resolver + `updated_stamp` + `--local-exclude`), warnings, exclusions.
- `scripts/handoff.py` — generated `ALIAS_PROGRESSION` markers, `COMMAND_TO_PHASE` extension, `cmd_next()` intra-phase `3b`/`7` fix, `cmd_release()` normalization, self-test cases.
- `scripts/validate_skills.py` — validate `aliases/manifest.json`, 56 `ALIAS.md` files, `data/harnesses.json`, and `ALIAS_PROGRESSION` parity.
- `scripts/check_clean_profile.sh` — keep `len(sdlc_cmds) == 25`, add `len(aliases) == 56` from `$ROOT/aliases/manifest.json`.
- `scripts/local-ci.sh` — add `export_harnesses.py --self-test`.
- `.opencode/skills/sdlc-auto-route/SKILL.md`, `AGENTS.md`, `docs/COMMAND_REFERENCE.md` (fix lines `10` and `13`), `docs/HARNESS_COMPATIBILITY.md`, `docs/USER_GUIDE.md`, `README.md`.

### Files Strictly Untouched
- `.agents/skills/**`, `.agents/rules/**`, `.opencode/commands/addyosmani/**`, `vendor/**`, `VENDOR_MANIFEST.json`.

### Verification Gate
1. `wc -l AGENTS.md` (`<= 145`) and `wc -l .opencode/skills/sdlc-auto-route/SKILL.md` (`< 120`).
2. `python3 scripts/export_harnesses.py --self-test` and `python3 scripts/handoff.py --self-test` (incl. `3b-1 -> 3b-2` and `7-1 -> 7-2`).
3. `python3 scripts/export_harnesses.py --harness all --out "$TMPDIR/sdlc-alias-export"` (verify TOML, `81` OpenCode commands, `63` Antigravity router+alias `SKILL.md` in `full` / `4` in `slim`, `17` `.agents/agents/*.md` referencing `vendor/agents/egm/*.md`, `disable-slash-command: true` OFF in multi-harness `--harness all` and ON in solo `antigravity`, no `.agents/workflows/` by default, zero `!` shell blocks), then clean up `$TMPDIR`.
4. `./scripts/install.sh` smoke tests into `$TMPDIR`: solo `--harness antigravity --skill-tier standard`, solo `--harness antigravity --preset full` (confirm budget warning + `disable-slash-command: true`), `--harness antigravity,codex` (confirm default OFF + opt-in `--antigravity-hide-vendored-slash`), standalone `--harness opencode` (confirm `81` commands), `--force --no-skills` with a pre-existing foreign skill (confirm preserved), `--harness claude --link-skills`, `--harness devin` (canonical `"windsurf"`), `--antigravity-legacy-workflows`, `--no-antigravity-agents`, `--check-upgrade` (zero drift on post-injection hashes), maintainer/source exclusions, then clean up `$TMPDIR`.
5. `./scripts/local-ci.sh`, `./scripts/check_clean_profile.sh --check` (`sdlc_cmds==25`, `aliases==56`), `python3 scripts/verify_vendor_integrity.py` (`196/196, 0 errors`), `validate_skills.py` (`desc_gt_500=2`).
6. `git status --short` confirms zero edits to protected vendored paths.
