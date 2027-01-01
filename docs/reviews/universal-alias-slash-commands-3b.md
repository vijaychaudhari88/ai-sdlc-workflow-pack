# Phase 3b Zero-Context EGM Goldfish Review — `docs/designs/universal-alias-slash-commands.md`

- **Target:** `docs/designs/universal-alias-slash-commands.md` (Draft v3, lines 1–292)
- **Date:** 2027-01-01
- **Verdict:** **`BLOCK`** — 3 `[BLOCKER]` defects (foreign-skill deletion on `--force --no-skills`, standalone OpenCode fast-path bypass, and `handoff.py` intra-phase alias overwrite) plus major gaps in `install.sh` scope, manifest contract, and emission matrix must be resolved before Stage 3 (`writing-plans`) or code implementation.

## Isolation Note

- **Parent orchestrator:** Ran inside the same conversation that drafted `docs/designs/universal-alias-slash-commands.md` (Stages 0–1), with global/project workspace instructions and AntiGem memory index visible in context. It did **not** leak author rationale or hints into any reviewer prompt.
- **6 Goldfish reviewers:** Each invoked via `invoke_subagent(TypeName="research")` in a fresh, isolated read-only context with **zero parent history**. Executed in 3 waves of `<= 2` parallel:
  - Wave 1: `egm-design` + `egm-zoom-out` (2 parallel)
  - Wave 2: `egm-codebase-details` + `egm-comprehension` (2 parallel)
  - Wave 3a: `egm-inventive-catalyst` (1)
  - Wave 3b: `egm-synthesizer` (1, returning report inline per `egm-synthesizer.md`'s override)
- **EGM skills read in full before Wave 1:**
  - `.agents/skills/egm-review/SKILL.md`
  - `.agents/skills/egm-review-loop/SKILL.md`
  - `.agents/skills/egm-resolve/SKILL.md`

## Summary

| Severity | Count | Affected Files |
| --- | --- | --- |
| 🔴 `[BLOCKER]` | 3 | `docs/designs/universal-alias-slash-commands.md`, `scripts/install.sh`, `scripts/handoff.py` |
| 🟡 `[MAJOR]` | 12 | `docs/designs/universal-alias-slash-commands.md`, `scripts/install.sh`, `scripts/export_harnesses.py`, `scripts/check_clean_profile.sh` |
| 🟢 `[MINOR]` | 7 | `docs/designs/universal-alias-slash-commands.md`, `scripts/install.sh`, `scripts/export_harnesses.py`, `scripts/validate_skills.py`, `scripts/local-ci.sh`, `docs/COMMAND_REFERENCE.md` |
| ℹ️ `[INFO]` | 2 | `docs/designs/universal-alias-slash-commands.md` |

## Reviewer Status

| Reviewer | Persona File | Wave | Status |
| --- | --- | --- | --- |
| `egm-design` | `vendor/agents/egm/design_critic.md` | 1 | completed |
| `egm-zoom-out` | `vendor/agents/egm/zoom_out.md` | 1 | completed |
| `egm-codebase-details` | `vendor/agents/egm/codebase_details.md` | 2 | completed |
| `egm-comprehension` | `vendor/agents/egm/comprehension.md` | 2 | completed |
| `egm-inventive-catalyst` | `vendor/agents/egm/inventive_catalyst.md` | 3a | completed |
| `egm-synthesizer` | `vendor/agents/egm/synthesizer.md` | 3b | completed |

## Numeric-Drift & Spec-vs-Disk Audit (`egm-review-loop`)

| Claim in Spec | Measured on Disk | Status |
| --- | --- | --- |
| `AGENTS.md` lines (`<= 145` cap) | `129` | OK |
| `.opencode/skills/sdlc-auto-route/SKILL.md` lines (`< 120` cap) | `58` | OK |
| `.agents/skills/` vendored skills | `113` | OK |
| `.opencode/skills/` pack-owned skills | `1` (`sdlc-auto-route`) | OK |
| `.opencode/agents/` total (`11` `sdlc-*` + `6` `egm-*`) | `17` | OK |
| `.opencode/commands/sdlc*.md` canonical commands | `25` | OK |
| `vendor/agents/egm/*.md` files | `10` (6 review personas referenced by `egm-*.md`) | OK |
| §3.2 alias table IDs (`21 + 19 + 16`) | `56` total, `56` unique | OK |
| `SLIM_COMMAND_STEMS` (`export_harnesses.py:36`) | `{"sdlc", "sdlc-fast", "sdlc-full", "sdlc-tutor"}` | OK |
| `check_clean_profile.sh` asserts (lines 57–59) | `sdlc==11`, `egm==6`, `sdlc_cmds==25` | OK (must specify `aliases/manifest.json` source for `len(aliases)==56`) |
| `validate_skills.py` baseline | `desc_gt_500=2`, `errors=0`, `portability_errors=0` | OK |
| `verify_vendor_integrity.py` baseline | `checked=196 entries=178 errors=0` | OK |
| `scripts/install.sh` `TMP_BASE="${TMPDIR:-/tmp}"` | Line **`350`** (spec cites `:335`) | DRIFT |
| `docs/COMMAND_REFERENCE.md` duplicate `/sdlc-fast` row | Lines **`10` and `13`** (spec cites `11–14`) | DRIFT |
| `scripts/handoff.py` `expected_cmd` overwrite | Line **`1069`** (`cmd_next` clobbers `3b-*` / `7-*`) | BLOCKER |
| `scripts/export_harnesses.py` `BANG_BLOCK` regex | Line `22`: `r"(?m)^\s*!\s*\S"` vs `validate_skills.py:138`: `r"!\s*`"` | DRIFT |

## Prioritized Findings (Blockers → Major → Minor → Info)

### 1. `--force` + `--no-skills` wipes foreign skills in `.agents/skills/` — `[BLOCKER]`
- **Lens:** `egm-design` (Blocker), `egm-inventive-catalyst` (Major), `egm-comprehension` (Major)
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§3.4, §3.5), `scripts/install.sh:984, 1337`
- **Issue:** Keeping `.agents/skills` in `managed_for()` when `--no-skills` is passed causes `rm -rf "$d"` under `--force`, while line 1337 skips restoring non-colliding foreign skills because it guards on `[ "$NO_SKILLS" -eq 0 ]`.
- **Fix:** Remove the `[ "$NO_SKILLS" -eq 0 ]` guard on foreign-skill restoration (restore whenever `$BACKUP/agents-skills` and `$SKILLS_DST` exist; extend to `.claude/skills` / `.cursor/skills`), and add a `--force --no-skills` test.

### 2. Standalone `--harness opencode` fast path (`EXPORT_PY=0`) bypasses `export_harnesses.py` — `[BLOCKER]`
- **Lens:** `egm-design` (Blocker), `egm-codebase-details` (Blocker)
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§3.4, §3.5), `scripts/install.sh:684-687, 757-760, 1030-1060`
- **Issue:** Standalone `--harness opencode` leaves `EXPORT_PY=0` and copies only the 25 canonical `.opencode/commands/sdlc*.md` files — skipping the 56 compiled aliases (ships 25 instead of 81).
- **Fix:** Set `NEED_PY=1; EXPORT_PY=1` for `opencode` (or compile aliases on the fast path) and add a standalone `--harness opencode` smoke test asserting 81 `/sdlc*` commands.

### 3. `handoff.py` `cmd_next()` clobbers intra-phase aliases in `3b`/`7` — `[BLOCKER]`
- **Lens:** `egm-zoom-out` (Blocker), `egm-codebase-details` (Blocker, Major), `egm-design` (Major), `egm-inventive-catalyst` (Major)
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§3.6), `scripts/handoff.py:906-925, 1059, 1067-1071`
- **Issue:** `cmd_next()` overwrites stored `next_command` whenever `fresh_session and phase_key in ("3b", "7")` and `next_command.split()[0] != expected_cmd`, silently replacing `/sdlc-3b-2`, `/sdlc-3b-3`, `/sdlc-3b-4`, `/sdlc-7-2`, and `/sdlc-7-3`. Also `COMMAND_TO_PHASE` defaults unknown numbered aliases to `"1"`, and `cmd_release()` assumes base phase slots (`"3b"`, `"7"`).
- **Fix:** Map all 56 alias IDs to canonical phase slots, allow intra-phase aliases matching `phase_key` in `cmd_next()`, normalize alias tokens before evaluating `review_completed` / phase-exit gates, and add `3b-1 → 3b-2` and `7-1 → 7-2` tests to `--self-test`.

### 4. Incomplete `scripts/install.sh` change list & duplicated harness-path / upgrade logic — `[MAJOR]`
- **Lens:** `egm-design`, `egm-zoom-out`, `egm-codebase-details`, `egm-inventive-catalyst`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§3.5, Detailed Implementation Plan), `scripts/install.sh:45, 296-328, 354-475, 627-652, 815-846, 1143-1163, 1236-1269`
- **Issue:** Spec lists only `managed_for()`, omitting `paths_for_harness()`, `CLI_ALL_HARNESSES` / `parse_harnesses()`, the 33-arg positional upgrade resolver + `updated_stamp`, and the `--local-exclude` dot-dir loop.
- **Fix:** Enumerate all coupled blocks explicitly and consolidate `managed_for()` + `paths_for_harness()` where practical.

### 5. Claude `--link-skills` conflicts with compiled router/alias `SKILL.md` exports — `[MAJOR]`
- **Lens:** `egm-design`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§3.4, §3.5), `scripts/install.sh:1061-1077`
- **Issue:** Symlinking `.claude/skills -> ../.agents/skills` collides with exporting compiled router + alias `SKILL.md` files into `.claude/skills/` (and exposes them to Antigravity's `disable-slash-command: true` pass when co-installed).
- **Fix:** Define explicit interaction rules (warn/disallow `--link-skills` with co-installed `antigravity`, or keep compiled alias skills intact without clobbering) and add a smoke test.

### 6. Shared `.agents/skills/` mutation default in multi-harness installs — `[MAJOR]`
- **Lens:** `egm-inventive-catalyst`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§2, §3.4, §3.5)
- **Issue:** Defaulting `disable-slash-command: true` ON for `antigravity` mutates shared `.agents/skills/` copies when co-installed with other `AGENTS_SKILLS_HARNESSES` targets.
- **Fix:** Default injection OFF when `>1` `AGENTS_SKILLS_HARNESSES` target is selected (require explicit `--antigravity-hide-vendored-slash`), and assert strict YAML `bool` for `dsh`.

### 7. YAGNI scope creep: ~28 unverified `best-effort` targets in `data/harnesses.json` — `[MAJOR]`
- **Lens:** `egm-zoom-out` (Major), `egm-inventive-catalyst` (Minor)
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§1, §3.3)
- **Issue:** Front-loading ~28 unverified community harness targets adds registry maintenance and validation overhead without active usage.
- **Fix:** Scope initial delivery to the 10 active targets (+ `cline`/`roo` self-test examples if desired), or explicitly document why the remaining entries ship now.

### 8. Prematurely inlining 6 verbatim EGM personas (~35 KB duplication) — `[MAJOR]`
- **Lens:** `egm-zoom-out`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§2, §3.4), `scripts/install.sh:1080-1086, 1287-1288`
- **Issue:** Inlining ~35 KB duplicates `vendor/agents/egm/`, which `install.sh` already copies when `HAS_CLI=1` (even under `--no-vendor`).
- **Fix:** Pick one: reuse copied `vendor/agents/egm/` files (simpler), **or** keep inlining, stop copying `vendor/agents/egm/` on Antigravity-only `--no-vendor`, and strip the stale `"Read vendor/agents/egm/... in full"` pointer line (see #22).

### 9. 11 redundant wrapper aliases & 56-file preload-budget bloat — `[MAJOR]`
- **Lens:** `egm-zoom-out`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§1, §3.1, §3.2)
- **Issue:** 11 single-hop wrapper aliases (`sdlc-0` → `sdlc-0-1`, ..., `sdlc-fb` → `sdlc-fb-1`) consume Antigravity's passive 20k-token preload budget alongside the 25 existing commands.
- **Fix:** Confirm whether all 56 aliases remain a hard requirement (per original user prompt) or whether wrappers should be trimmed.

### 10. Duplicated alias-progression graph between `aliases/manifest.json` and `scripts/handoff.py` — `[MAJOR]`
- **Lens:** `egm-inventive-catalyst` (Major), `egm-comprehension` (Major), `egm-zoom-out` (Minor)
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§2, §3.6)
- **Issue:** Spec omits the embedded map constant name/schema and parity-check fields; hand-maintaining two copies risks drift.
- **Fix:** Specify exact constant name/shape, auto-generate between `# BEGIN/END GENERATED` markers from `aliases/manifest.json`, and have `validate_skills.py` check freshness.

### 11. Missing harness-to-`command_format` emission matrix & fate of 18 non-router OpenCode commands — `[MAJOR]`
- **Lens:** `egm-comprehension`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§3.3, §3.4)
- **Issue:** Does not tabulate `command_format`, output dirs, and emitted counts (`full` vs `slim`) for all 10 `first_class` harnesses, or state what happens to the 18 non-router OpenCode commands on non-OpenCode harnesses.
- **Fix:** Add a concise 10-row matrix + one-sentence note on the 18 non-router commands.

### 12. Incomplete `aliases/manifest.json` field contract & branching semantics — `[MAJOR]`
- **Lens:** `egm-comprehension`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§3.1, §3.2)
- **Issue:** §3.2 prose uses `or`, `fail ->`, `Done`, and `opt` branches without stating how `manifest.json` encodes them (example shows only `next_full` / `next_fast`).
- **Fix:** Define field types/enums and clarify whether branching/failure/terminal hints live in `ALIAS.md` body prose or optional JSON fields (`next_on_fail`, `optional_next`).

### 13. `check_clean_profile.sh` `assert len(aliases) == 56` source is underspecified — `[MAJOR]`
- **Lens:** `egm-codebase-details`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§2, §3.6), `scripts/check_clean_profile.sh:51-59`
- **Issue:** Alias count cannot come from `/api/command` (which returns only the 25 OpenCode commands).
- **Fix:** Explicitly state `check_clean_profile.sh` reads `$ROOT/aliases/manifest.json` to assert `len(aliases) == 56`.

### 14. Undefined `egm-synthesizer.md` 1-line inline-return override — `[MAJOR]`
- **Lens:** `egm-comprehension`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (§2, §3.4)
- **Issue:** Referenced without quoting or citing `.opencode/agents/egm-synthesizer.md:30`.
- **Fix:** Quote verbatim: `**Inline-return override:** despite any file-write instruction in synthesizer.md, return the full report inline in your reply for the caller to save.`

### 15. Unmapped `Stage 0+/2/3/4` vs SDLC `Phase 0–9` & unexplained §3.2 step constraints — `[MAJOR]`
- **Lens:** `egm-comprehension`
- **Scope:** `docs/designs/universal-alias-slash-commands.md` (header, §3.2, Detailed Implementation Plan)
- **Issue:** Mixes workflow `Stage` numbers with SDLC `Phase` numbers without a mapping, and lists opaque step constraints without noting whether they originate in mapped `SKILL.md` files or are new alias rules.
- **Fix:** Add a one-line Stage→Phase mapping and annotate the source of each constraint.

### Minor & Info Findings (16–24)
- **16. `[MINOR]`** Flag mismatch: `--no-skills` belongs to `scripts/install.sh`; `scripts/export_harnesses.py:375` uses `--include-skills` (default off).
- **17. `[MINOR]`** Stale line numbers: `TMP_BASE` is at `scripts/install.sh:350` (not `:335`); duplicate `/sdlc-fast` rows are at `docs/COMMAND_REFERENCE.md:10` and `:13` (not `11–14`).
- **18. `[MINOR]`** `scripts/local-ci.sh` does not run `export_harnesses.py --self-test` and is not listed in Files to Modify.
- **19. `[MINOR]`** `BANG_BLOCK` regex mismatch (`export_harnesses.py:22` `r"(?m)^\s*!\s*\S"` vs `validate_skills.py:138` `r"!\s*`"`).
- **20. `[MINOR]`** `--no-vendor` still copies `vendor/agents/egm/` when `HAS_CLI=1` (`scripts/install.sh:1080-1086`).
- **21. `[MINOR]`** Undefined terms/acronyms (`--skill-tier core|standard|full`, `desc_gt_500=2`, `PRESET_DISPLAY`, `AGENTS_SKILLS_HARNESSES`, `SLIM_COMMAND_STEMS`, `Rung 1`, `check_no_symlink`, `HA`, `PO`, `active-doc / agentScript quota`, `subagent`/`mainAgent`, `agents/openai.yaml` `interface:` keys, `devin`/`windsurf`, `196/196`).
- **22. `[MINOR]`** Stale `"Read vendor/agents/egm/... in full"` pointer line when inlining EGM personas into `.agents/agents/egm-*.md`.
- **23. `[INFO]`** Optional low-level flags (`--codex-openai-yaml`, `--include-legacy-commands`, `--antigravity-legacy-workflows`, `additional` harnesses) could ship in a follow-up.
- **24. `[INFO]`** Briefly explain `$` (Codex) and `@` (Devin) footer prefixes and header status wording.

## Cross-Reviewer Contradictions

1. **Inline EGM personas vs reuse `vendor/agents/egm/`:** `egm-zoom-out` favors reusing copied `vendor/agents/egm/`; `egm-design`/`egm-codebase-details` note `--no-vendor` already copies them when `HAS_CLI=1`; `egm-inventive-catalyst`/`egm-comprehension` assume inlining stays and flag stale pointers + unquoted override.
2. **`additional` (~28 `best-effort`) harness scope:** `egm-zoom-out`/`egm-inventive-catalyst` recommend trimming to the 10 active targets (+ `cline`/`roo` self-test fixtures); spec includes ~28 upfront per prompt.
3. **Multi-harness `disable-slash-command: true` default:** Spec defaults ON for `antigravity` with a warning; `egm-inventive-catalyst` recommends defaulting OFF when `>1` `AGENTS_SKILLS_HARNESSES` target is selected.

## Resolution Options (for `egm-resolve` before Stage 3)

| # | Finding | Proposed Resolution (`PROPOSE FIX` / Decision Needed) |
| --- | --- | --- |
| 1 | `[BLOCKER]` `--force --no-skills` wipes foreign skills | **PROPOSE FIX:** Remove `[ "$NO_SKILLS" -eq 0 ]` guard on foreign-skill restoration (cover `.agents/skills`, `.claude/skills`, `.cursor/skills`) + add smoke test. |
| 2 | `[BLOCKER]` OpenCode `EXPORT_PY=0` bypass | **PROPOSE FIX:** Set `NEED_PY=1; EXPORT_PY=1` for `opencode` so standalone OpenCode emits all 81 commands + add smoke test. |
| 3 | `[BLOCKER]` `handoff.py` `cmd_next()` / `COMMAND_TO_PHASE` | **PROPOSE FIX:** Extend `COMMAND_TO_PHASE`, allow intra-phase `3b`/`7` aliases in `cmd_next()`, normalize alias phase slots in `cmd_release()`, add self-tests. |
| 4 | `[MAJOR]` Incomplete `install.sh` change list | **PROPOSE FIX:** Explicitly list `paths_for_harness()`, `CLI_ALL_HARNESSES`/`parse_harnesses()`, upgrade resolver/`updated_stamp`, and `--local-exclude` loop. |
| 5 | `[MAJOR]` Claude `--link-skills` conflict | **PROPOSE FIX:** Warn/disallow `--link-skills` when co-installed with `antigravity` and preserve compiled alias skills without clobbering. |
| 6 | `[MAJOR]` Shared `.agents/skills/` mutation default | **DECISION:** Default `disable-slash-command: true` **OFF** when `>1` `AGENTS_SKILLS_HARNESSES` target is selected (recommended), or keep ON with warning. |
| 7 | `[MAJOR]` ~28 `best-effort` harnesses | **DECISION:** Keep 10 active + `cline`/`roo` self-test examples (leaner), or keep all ~28 marked `"best-effort"` per original prompt. |
| 8 | `[MAJOR]` Inline EGM personas vs reuse `vendor/agents/egm/` | **DECISION:** Keep inlining (strip stale `"Read vendor/agents/egm/..."` pointer, quote `egm-synthesizer.md:30` override, skip copying `vendor/agents/egm/` on Antigravity-only `--no-vendor`), **or** reuse existing `vendor/agents/egm/` copy. |
| 9 | `[MAJOR]` 56 aliases (incl. 11 wrappers) | **CONTEST / ESCALATE:** Original prompt explicitly requires `ALIAS_COUNT: 56` (11 wrappers + `sdlc-2` + 44 sub-steps). Keep `56` unless user wants to trim wrappers. |
| 10 | `[MAJOR]` `handoff.py` embedded map duplication | **PROPOSE FIX:** Specify exact constant/schema, generate between `# BEGIN/END GENERATED` markers from `aliases/manifest.json`, and verify freshness in `validate_skills.py`. |
| 11 | `[MAJOR]` Missing emission matrix | **PROPOSE FIX:** Add 10-row `first_class` emission matrix (`command_format`, dirs, `full`/`slim` counts, fate of 18 non-router OpenCode commands). |
| 12 | `[MAJOR]` `manifest.json` branching contract | **PROPOSE FIX:** Document exact field types/enums and state that `or` / `fail ->` / `Done` edges live in `ALIAS.md` prose (or optional `next_on_fail` / `optional_next` fields). |
| 13 | `[MAJOR]` `check_clean_profile.sh` source | **PROPOSE FIX:** Specify reading `$ROOT/aliases/manifest.json` for `assert len(aliases) == 56`. |
| 14 | `[MAJOR]` Unquoted `egm-synthesizer.md` override | **PROPOSE FIX:** Quote `.opencode/agents/egm-synthesizer.md:30` verbatim. |
| 15–24 | `[MAJOR]`/`[MINOR]`/`[INFO]` polish | **PROPOSE FIX:** Fix line refs (`install.sh:350`, `COMMAND_REFERENCE.md:10, 13`), clarify `--include-skills` vs `--no-skills`, add `BANG_BLOCK` note, add Stage→Phase gloss, define acronyms/identifiers, add `local-ci.sh` decision. |

## Resolutions Applied (Draft v4)

All 24 findings resolved in `docs/designs/universal-alias-slash-commands.md` (Draft v4):
- **Confirmed decisions:** #6 default `disable-slash-command: true` ON for solo `antigravity`, OFF when `>1` `AGENTS_SKILLS_HARNESSES` target selected (strict YAML bool); #7 keep ~28 `additional` targets as declarative `"best-effort"` data rows sharing generic emitters (excluded from `--harness all`); #8 **reuse** 6 copied `vendor/agents/egm/*.md` personas (no ~35 KB inlining; ensure `antigravity` sets `HAS_CLI=1`); #9 keep all **56** aliases.
- **Blockers resolved:** #1 remove `[ "$NO_SKILLS" -eq 0 ]` guard in `scripts/install.sh:1337` (cover `.agents/skills`, `.claude/skills`, `.cursor/skills`) + smoke test; #2 set `NEED_PY=1; EXPORT_PY=1` for standalone `opencode` (`81` commands) + smoke test; #3 extend `COMMAND_TO_PHASE`, allow intra-phase `3b`/`7` aliases in `cmd_next()`, normalize alias tokens in `cmd_release()`, add `3b-1 -> 3b-2` and `7-1 -> 7-2` tests.
- **Majors/Minors/Info resolved:** #4 enumerated all 6 `install.sh` blocks; #5 specified Claude `--link-skills` behavior; #10 specified generated `ALIAS_PROGRESSION` markers (`--sync-handoff`) + `validate_skills.py` parity check; #11 added 10-row emission matrix + fate of 18 non-router OpenCode commands; #12 defined `manifest.json` field contract (`next_on_fail`, `optional_next`, `"done"`); #13 specified `check_clean_profile.sh` reads `$ROOT/aliases/manifest.json`; #14 quoted `egm-synthesizer.md:30` verbatim; #15 added Stage→Phase mapping + *(skill)*/*(alias)* provenance tags; #16–#24 fixed `--include-skills` vs `--no-skills`, line refs (`install.sh:350`, `COMMAND_REFERENCE.md:10, 13`), added `scripts/local-ci.sh`, reconciled `BANG_BLOCK` regex, added pack glossary, removed obsolete persona-cap exception.

## Targeted Re-Verification Wave (Draft v4)

- **`egm-design`:** **`PASS_WITH_CHANGES`**
  - Blockers #1, #2 and Majors #6, #8 resolved cleanly; Major #5 resolved with minor nit.
  - **1 subtle edge case to handle during Stage 3/4:** In `scripts/handoff.py` `cmd_release()`, only base/terminal phase completion (`3b`/`3b-4`, `7`/`7-2`/`7-3` or explicit `--complete 3b`/`--complete 7`) may mark the phase slot done and clear `fresh_review_required = False`. Intermediate intra-phase releases (`3b-1..3b-3`, `7-1`) must keep `fresh_review_required = True`.
  - **Nits:** (a) note actual backup paths (`$BACKUP/claude/skills`, `$BACKUP/cursor/skills`, `$BACKUP/agents-skills`) and skip restoring `.claude/skills` when symlinked; (b) list `--link-skills` / `--skip-claude-skills-copy` under §3.4 exporter CLI flags; (c) preserve backticks around `` `synthesizer.md` `` in the `egm-synthesizer.md:30` quote.
- **`egm-codebase-details`:** **`PASS_WITH_CHANGES`**
  - Architecture, §3.1 `aliases/manifest.json` contract, §3.3 10-row emission matrix, `BANG_BLOCK`, `check_clean_profile.sh:59`, `local-ci.sh`, `docs/COMMAND_REFERENCE.md:10, 13`, `AGENTS.md` (129 lines), and `sdlc-auto-route/SKILL.md` (58 lines) all verified clean.
  - **1 argparse omission to handle during Stage 3/4:** `scripts/handoff.py` rejects non-`PHASE_SLOTS` tokens via `choices=PHASE_SLOTS` on `--phase` (`:1870, :1878`), `--complete` (`:1885`), and `--skip` (`:1886`). Those parser definitions must accept/normalize alias tokens before `cmd_release()`.
  - **Exact line-number corrections (for Stage 3 plan):**
    - `scripts/install.sh`: `CLI_ALL_HARNESSES` `:50`, `parse_harnesses()` `:294-334`, `updated_stamp` `:691-713`, standalone `opencode` `:757-760` + `:1034-1051`, `managed_for()` `:815-845`, `rm -rf "$d"` `:989`, `--link-skills` `:1063-1077`, `vendor/agents/egm` copy `:1081-1086`, `--local-exclude` `:1122-1156`, `paths_for_harness()` `:1240-1270`.
    - `scripts/export_harnesses.py`: `--include-skills` `:370`.
    - `scripts/validate_skills.py`: `r"!\s*`"` `:144` and `:240`.
    - `scripts/handoff.py`: `COMMAND_TO_PHASE` `:908-927`.
