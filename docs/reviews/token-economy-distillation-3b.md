# EGM Goldfish Review (Stage 2 / 3b): `docs/designs/token-economy-distillation.md`

- **Target:** `docs/designs/token-economy-distillation.md` (base commit `14b76dc7c8b6307a1d1494ceb944d0bb2ab8a689`)
- **Review Date:** `2027-01-02`
- **Skills Loaded:**
  - `.agents/rules/egm.md`
  - `.agents/skills/egm-review/SKILL.md`
  - `.agents/skills/egm-review-loop/SKILL.md`
  - `.agents/skills/egm-resolve/SKILL.md`

## Isolation Note

All 6 reviewers ran as fresh-context, read-only `research` subagents with zero parent conversation history, zero author rationale, and zero leading hints. Each received only its persona path under `vendor/agents/egm/`, the target design document, and neutral live repo paths (except `comprehension`, which audited self-containment without external repo files). Execution respected the max-2 parallel subagent cap across 4 sequential waves:

- **Wave 1 (2 parallel):** `design_critic.md`, `zoom_out.md`
- **Wave 2 (2 parallel):** `codebase_details.md`, `comprehension.md`
- **Wave 3a (1):** `inventive_catalyst.md` (`Mode: REVIEW`)
- **Wave 3b (1):** `synthesizer.md` (inline-return override; read-only)

No source files, specs, manifests, or docs were edited during Waves 1–3b.

## Verdict

**`FAIL — REVISE BEFORE STAGE 3`**

| Severity | Count |
| --- | --- |
| `[BLOCKER]` | 1 |
| `[MAJOR]` | 8 |
| `[MINOR]` | 7 |
| `[INFO]` | 4 |

| Reviewer | Status |
| --- | --- |
| `design_critic` | `completed` |
| `zoom_out` | `completed` |
| `codebase_details` | `completed` |
| `comprehension` | `completed` |
| `inventive_catalyst` | `completed` |
| `synthesizer` | `completed` |

## Stage 6 Verbatim Intent Check (`comprehension`)

**What this proposes:**
> "This document proposes distilling concepts from two deduplicated PDF research reports on agentic coding token optimization into existing documentation and templates without adding new commands, agents, or mandatory external tools. It creates two new files—a lazy-loaded checklist (`docs/checklists/token-economy.md`) covering seven pillars, a comparative decision matrix, an anti-pattern diagnostic table, and optional tools, plus an exploration-only ignore template (`templates/AGENTIGNORE.example`)—and makes small edits to `templates/SUBAGENT_BRIEF.md`, `docs/checklists/ui-review.md`, and four agent prompt files (`.opencode/agents/sdlc-{foundation,coding,qa,review}.md`). It also wires the two new files into `scripts/install.sh`, updates file counts and brief mentions in five documentation files, and registers a new `pdf-token-economy-optimization` entry in `DISTILL_MANIFEST.json`. It explicitly rejects creating a `CONTEXT_LEDGER.md`, mandatory 4-minute keep-alive pings, an unsafe shell test wrapper from the PDF, volatile model benchmark tables, and new commands or agents."

**How the existing system works, per this document:**
> "The repository (`ai-sdlc-workflow-pack`) contains 6 checklists in `docs/checklists/`, 11 templates in `templates/`, 11 SDLC agents plus 6 EGM subagents in `.opencode/agents/`, 25 main slash commands plus 56 aliases (81 total), and immutable vendored files tracked in `VENDOR_MANIFEST.json` alongside distilled entries tracked in `DISTILL_MANIFEST.json`. An installer script (`scripts/install.sh`) holds a hardcoded 10-file `CHECKLIST_FILES` list copied when `--include-checklists` is passed, while excluding maintainer-only files (such as `VENDOR_MANIFEST.json`, `DISTILL_MANIFEST.json`, `scripts/sync_vendor.py`, `scripts/check_upstream_updates.py`, `docs/DISTILLATION_GUIDE.md`, `aliases/`, and `data/harnesses.json`). Existing scripts handle redacted execution logging (`scripts/prove_run.py`, writing `0600` logs to `$TMPDIR/sdlc-proofs/*.log` with 1-line stdout summaries), provenance and upstream checks (`scripts/check_upstream_updates.py`), skill validation (`scripts/validate_skills.py`), profile verification (`scripts/check_clean_profile.sh`), vendored integrity verification (`scripts/verify_vendor_integrity.py`), and CI (`scripts/local-ci.sh`). Durable state is owned by existing artifacts (`AGENTS.md`, `CONSTRAINTS.md`, `GLOSSARY.md`, `docs/adr/`, `plans/`, `docs/designs/`, and `scripts/handoff.py`), and `CONTEXT_LEDGER.md` was previously rejected."

## Numeric-Drift Audit

### Live Baseline Checks (executed read-only)

| Check | Live Result | Spec Match? |
| --- | --- | --- |
| `AGENTS.md` | `130/145` lines | Exact match |
| `.opencode/skills/sdlc-auto-route/SKILL.md` | `58/120` lines | Exact match |
| `scripts/prove_run.py` | `128` lines | Exact match |
| `docs/checklists/` (6 files) | `digital-twin.md` `27/45`, `review-lean.md` `33/35`, `security-gate.md` `33/70`, `ui-craft.md` `27/50`, `ui-native.md` `50/50`, `ui-review.md` `48/50` | Exact match |
| `templates/` (11 files) | `ADR.md` `34`, `DRIFT_REPORT.md` `45`, `GLOSSARY.md` `22`, `MERGE_EVIDENCE.md` `92`, `POSTMORTEM.md` `78`, `RELEASE_PLAN.md` `66`, `SPEC-DELTA.md` `32/35`, `SPEC.md` `71`, `SUBAGENT_BRIEF.md` `25/35`, `TICKET.md` `59`, `feature_list.json` `26` | Exact match |
| `python3 scripts/verify_vendor_integrity.py` | `VENDOR_INTEGRITY: checked=196 entries=178 errors=0` | Exact match |
| `python3 scripts/validate_skills.py` | `skills=113 own_skills=1 agents=11 egm_subagents=6 commands=25 aliases=56 profiles=10 workflows=2 tiers=14/64 desc_gt_500=2 portability_errors=0 errors=0 warnings=22` | Exact match |
| `./scripts/check_clean_profile.sh --check` | `CLEAN_PROFILE: config_docs=4 agents_total=24 sdlc_agents=11 egm_subagents=6 sdlc_commands=25 aliases=56` (`PASS`) | Exact match |
| `python3 scripts/check_upstream_updates.py --offline --track all` | `UPSTREAM CHECK (mode=offline, track=all, verbatim=6, distilled=22, drift_found=false)` | Exact match |
| `python3 scripts/check_upstream_updates.py --provenance` | Exits `0`; **mutually exclusive** with `--offline` (must be invoked separately) | Spec §6 notes them as separate commands |
| `CONTEXT_LEDGER` refs on disk | Only `DISTILL_MANIFEST.json:150` and `docs/DISTILLATION_GUIDE.md:29` (as rejected) plus the draft spec | Exact match |

### Hardcoded `10 -> 12` / Count Locations Verified

| File & Line(s) | Current Live Value | In Spec? |
| --- | --- | --- |
| `scripts/install.sh:60` | `CHECKLIST_FILES` (10 files) | Yes |
| `scripts/install.sh:123` | `--include-checklists` help text `(10 files)` | Yes |
| `AGENT_INSTALL.md:30` | `10 checklists/templates` | Yes |
| `docs/USER_GUIDE.md:12` | `# 10 checklists/templates` | Yes |
| `README.md:25,26,69,74,308-317,399,434` | `**11**`, `**6**`, `10 checklists/templates`, `**10**` + inline filename list, bullet list, `22` (x2) | Partially — spec understates as `4–6 lines` (actual: `8–9 lines` across 7 places) |
| `docs/DISTILLATION_GUIDE.md:45-49` | `Checklists (6 of --include-checklists 10)`, `Templates (4 of --include-checklists 10)`, `distilled=17`, `ui-native.md` `42/50L`, `review-lean.md` `30/35L` | Not listed (pre-existing drift from `f7024a1`) |

### `scripts/check_upstream_updates.py` Validator Audit

- `validate_distill_entries()` (lines 58–118): requires `https://` `source_repo`, 40-char lowercase hex `source_sha`, `update_policy: "human-triage"`, `YYYY-MM-DD` `last_reviewed`, non-empty string lists (`source_paths`, `target_files`, `what_taken`, `what_skipped`), existing `target_files`, and live line count `<= max_lines`. It accepts `mode: "concept-rewrite"`, non-empty `attached:` strings in `source_paths`, and overlapping `target_files`. It does **not** enforce matching `max_lines` across entries targeting the same file (that rule is convention in `docs/DISTILLATION_GUIDE.md:174`).
- `evaluate_entries()` (lines 194–245): when `--online` runs, there is **no** self-repo or manual-only skip guard. It executes `git ls-remote <source_repo> HEAD` and GitHub Compare API against `source_repo` on every run. Because `attached:` paths never match `filter_adopted_changes()` against real repo paths, newer commits yield **`IRRELEVANT_CHANGE`** (`drift_found=false`) — **not** `DRIFT_RELEVANT` — unless the repo is private, unreachable, or rate-limited, which yields **`SOURCE_MISSING_OR_RATE_LIMITED`** (`drift_found=true`).
- `--offline` and `--provenance` are in a `mutually_exclusive_group()` and cannot be combined in one invocation.
- `scripts/validate_skills.py` checks `!` + backtick shell blocks only in `.opencode/commands/sdlc*.md` (line 242) and `aliases/*/ALIAS.md` (line 389), not in `docs/checklists/*.md`, `templates/*.md`, or `.opencode/agents/*.md`.

## Ranked Findings

### 1. `[BLOCKER]` Unresolved `DISTILL_MANIFEST.json` self-repo & `attached:` provenance contract
- **Reviewers:** `zoom_out`, `design_critic`, `codebase_details`, `comprehension`, `inventive_catalyst`
- **Location:** `docs/designs/token-economy-distillation.md` (§1, §4); `scripts/check_upstream_updates.py`; `docs/DISTILLATION_GUIDE.md` (Step B3)
- **Discrepancy:** The spec defers deciding how a self-repo `source_repo` with `attached:` `source_paths` works in `DISTILL_MANIFEST.json`, and inaccurately states newer commits cause "false-positive upstream-drift notices" (`DRIFT_RELEVANT`). In `scripts/check_upstream_updates.py`, `attached:` paths never match `filter_adopted_changes()`, so `--online` runs `ls-remote` and GitHub Compare against `main` indefinitely and returns `IRRELEVANT_CHANGE` (or `SOURCE_MISSING_OR_RATE_LIMITED` with `drift_found=true` if private/unreachable/rate-limited/404). `attached:` also violates `docs/DISTILLATION_GUIDE.md` Step B3 (`source_paths` must be exact repo-relative upstream paths).
- **Fix:** Resolve the provenance contract before approval (Decision 1 below) and correct the `IRRELEVANT_CHANGE` / `SOURCE_MISSING_OR_RATE_LIMITED` description.

### 2. `[MAJOR]` `docs/checklists/token-economy.md` (`<= 105L`) bundles reference report into a checklist
- **Reviewers:** `zoom_out`, `inventive_catalyst`
- **Location:** `docs/designs/token-economy-distillation.md` (§2, §3); `docs/DISTILLATION_GUIDE.md` (Step B1)
- **Discrepancy:** At `<= 105L`, the proposed checklist is more than 2x the largest existing checklist (`ui-native.md` 50L, `ui-review.md` 48L, `review-lean.md` 33L, `security-gate.md` 33L). This violates `docs/DISTILLATION_GUIDE.md` Step B1 (prefer extending existing lean files) and undermines the document's own token-economy goal by loading theory, matrices, and catalogs into a checklist.
- **Fix:** Split terse binary pass/fail checks (`<= 45–50L`) into `docs/checklists/` and keep reference theory, decision matrices, anti-pattern diagnostics, and optional tools in `docs/designs/`.

### 3. `[MAJOR]` `templates/AGENTIGNORE.example` (`<= 32L`) is YAGNI and causes unnecessary churn
- **Reviewers:** `zoom_out`, `design_critic`
- **Location:** `docs/designs/token-economy-distillation.md` (§2 item 9, §3); `scripts/install.sh` (lines 60, 123); `README.md`; `docs/USER_GUIDE.md`; `AGENT_INSTALL.md`
- **Discrepancy:** No pack script or agent consumes `templates/AGENTIGNORE.example` automatically, yet adding it forces `CHECKLIST_FILES` and `10 -> 12` count updates across four files. The spec also omits that the template is manual-only.
- **Fix:** Drop `templates/AGENTIGNORE.example` (keep the snippet inline in `docs/designs/`). If kept, explicitly state no pack script reads it.

### 4. `[MAJOR]` Missing cross-flag install dependencies and unspecified `--include-scripts` / `--include-hooks` contents
- **Reviewers:** `design_critic`, `codebase_details`, `comprehension`
- **Location:** `docs/designs/token-economy-distillation.md` (§2 item 7, §5)
- **Discrepancy:** `token-economy.md` §7 references `.githooks/` (shipped by `--include-hooks`, not `--include-checklists` or `--include-scripts`) and scripts (shipped by `--include-scripts`), which may be absent under `--include-checklists --no-scripts --no-hooks`. The spec never lists which scripts `--include-scripts` ships, so target-install completeness cannot be verified.
- **Fix:** Document what `--include-checklists`, `--include-scripts`, and `--include-hooks` each ship, and either remove cross-flag references from `token-economy.md` or guard them explicitly with `(when installed)`.

### 5. `[MAJOR]` `docs/checklists/ui-review.md` (48/50L) has zero headroom and wrong phase fit
- **Reviewers:** `zoom_out`, `inventive_catalyst`, `design_critic`, `codebase_details`
- **Location:** `docs/designs/token-economy-distillation.md` (§2 item 5, §3); `docs/checklists/ui-review.md`; `DISTILL_MANIFEST.json`
- **Discrepancy:** §2 item 5 calls the edit a "1-line supplement" while §3 budgets `50 (was 48)` (+2 lines). Five shared `DISTILL_MANIFEST.json` entries cap `ui-review.md` at `50` lines, leaving 0 headroom and no room for a blank line + heading + bullet. Substantively, A11y-tree vs. raw-DOM perception is a runtime browser-agent tooling concern, not a Phase 7 static diff-review check.
- **Fix:** Remove the `ui-review.md` addition (preferred) or bump `max_lines` to `55` across all 5 shared entries.

### 6. `[MAJOR]` Re-documentation of existing scripts/hooks and unbundled 10-tool catalog
- **Reviewers:** `zoom_out`, `design_critic`, `comprehension`
- **Location:** `docs/designs/token-economy-distillation.md` (§2 items 7 & 10)
- **Discrepancy:** Re-documenting existing scripts and hooks duplicates `README.md`, `AGENTS.md`, and `docs/CONTROL_PLANES.md`. §2 item 7 conflates existing pack scripts (`check_protected_diff.py`, `check_careful.py`, `prove_run.py`, `check_verify_drift.py`, `sanitize_untrusted.py`) with external project-supplied CI checks (AST/stub detection, strict typecheck, assertion-count >= baseline). The 10-tool optional catalog is unexplained, violates YAGNI, and will rot quickly.
- **Fix:** Link to canonical docs instead of duplicating script/hook lists; separate pack scripts from target-project CI checks; cut or move the 10-tool catalog out of the checklist.

### 7. `[MAJOR]` Unreproducible external PDF provenance
- **Reviewers:** `design_critic`, `comprehension`
- **Location:** `docs/designs/token-economy-distillation.md` (Header, §4)
- **Discrepancy:** Source PDFs lack SHA-256 digests, authors, publication dates, URLs, and storage locations.
- **Fix:** Record bibliographic metadata, SHA-256 digests, and storage/availability status in the design doc header (or explicitly state they are unarchived local inputs).

### 8. `[MAJOR]` Undefined "6 non-negotiable invariants" and acronym `CCR`
- **Reviewers:** `comprehension`, `design_critic`
- **Location:** `docs/designs/token-economy-distillation.md` (§2 item 4)
- **Discrepancy:** Refers to "6 non-negotiable invariants" without listing them and uses "CCR" ("CCR caveats (TTL expiry, local CORS)") without defining the acronym.
- **Fix:** Define `CCR` on first use and enumerate or link the 6 invariants.

### 9. `[MAJOR]` Unexplained count mismatch: 17 repo files vs. `CHECKLIST_FILES` (`10 -> 12`)
- **Reviewers:** `comprehension`
- **Location:** `docs/designs/token-economy-distillation.md` (§1, §3, §5)
- **Discrepancy:** The spec cites 6 checklists + 11 templates (17 files) but tracks `CHECKLIST_FILES` as `10 -> 12` without explaining which 7 files are excluded.
- **Fix:** List which 10 files belong to `CHECKLIST_FILES` and why the other 7 are excluded.

### 10. `[MINOR]` Understated `README.md` edit scope
- **Reviewers:** `design_critic`, `codebase_details`
- **Location:** `docs/designs/token-economy-distillation.md` (§3); `README.md` (lines 25, 26, 69, 74, 308–317, 399, 434)
- **Discrepancy:** §3 estimates `4–6 lines`, but live `README.md` needs `8–9 lines` across 7 locations (including the inline filename list around line 74).
- **Fix:** Update the line-count estimate and list all 7 locations.

### 11. `[MINOR]` Manual `10 -> 12` count sync across 6 files
- **Reviewers:** `inventive_catalyst`
- **Location:** `docs/designs/token-economy-distillation.md` (§1, §3); `scripts/install.sh`
- **Discrepancy:** Hardcoded counts across multiple docs drift easily on every checklist/template addition.
- **Fix:** Derive the count dynamically from `CHECKLIST_FILES` in `scripts/install.sh --help` (`set -- $CHECKLIST_FILES; echo $#`).

### 12. `[MINOR]` Asymmetric doc sprawl in `docs/CONTROL_PLANES.md` and `docs/HARNESS_COMPATIBILITY.md`
- **Reviewers:** `zoom_out`
- **Location:** `docs/designs/token-economy-distillation.md` (§3); `docs/CONTROL_PLANES.md`; `docs/HARNESS_COMPATIBILITY.md`
- **Discrepancy:** Neither file currently lists any existing checklists or templates; adding only the 2 new ones creates inconsistency.
- **Fix:** Drop edits to both files.

### 13. `[MINOR]` Unquantified always-loaded token/byte tax in 4 core agents & `SUBAGENT_BRIEF.md`
- **Reviewers:** `zoom_out`, `design_critic`, `inventive_catalyst`
- **Location:** `docs/designs/token-economy-distillation.md` (§3, §5); `.opencode/agents/sdlc-{foundation,coding,qa,review}.md`
- **Discrepancy:** Existing pointers in `sdlc-qa.md:64` and `sdlc-review.md:58-63` do not use `(when installed)`. Adding 1 line to 4 core agents taxes every session (even with `--no-checklists`), and the spec omits approximate byte/token overhead.
- **Fix:** Quantify the overhead or remove standing pointers from core agents in favor of on-demand loading.

### 14. `[MINOR]` §6 verification omits `check_upstream_updates.py --self-test`
- **Reviewers:** `design_critic`
- **Location:** `docs/designs/token-economy-distillation.md` (§6)
- **Discrepancy:** `scripts/local-ci.sh` does not run `python3 scripts/check_upstream_updates.py --self-test`.
- **Fix:** Add it explicitly to §6 verification commands (especially if `check_upstream_updates.py` or `DISTILL_MANIFEST.json` changes).

### 15. `[MINOR]` `validate_skills.py` shell-block check does not cover proposed target files
- **Reviewers:** `codebase_details`
- **Location:** `docs/designs/token-economy-distillation.md` (§5, §6); `scripts/validate_skills.py` (lines 242, 389)
- **Discrepancy:** `validate_skills.py` checks `!` + backtick shell blocks only in `.opencode/commands/sdlc*.md` (line 242) and `aliases/*/ALIAS.md` (line 389), not in `docs/checklists/*.md`, `templates/*.md`, or `.opencode/agents/*.md`.
- **Fix:** Do not cite `validate_skills.py` as catching unsafe shell blocks in checklists, templates, or agent prompts; add a manual review check or explicit grep in §6.

### 16. `[MINOR]` Undefined workflow terms, labels, and smoke-test flags
- **Reviewers:** `comprehension`
- **Location:** `docs/designs/token-economy-distillation.md` (Header, §1, §2, §4, §6)
- **Discrepancy:** Uses without definition: "Stage 0/1/2" workflow; "binary/PDF byte-size routing warning" threshold/action (§2 item 6); bare script names and anti-pattern labels (§2 items 7 & 10); "OpenCode" / "EGM" labels and `11+6` / `25+56` splits; smoke-test flags (`--harness antigravity`, `dsh`, `--skill-tier standard`, `--preset full`, `--link-skills`, `--check-upgrade`).
- **Fix:** Add concise inline definitions on first use or link to the canonical doc defining each term/flag.

### 17. `[INFO]` Volatile provider TTL break-even multipliers
- **Reviewers:** `inventive_catalyst`
- **Location:** `docs/designs/token-economy-distillation.md` (§2)
- **Note:** Multipliers (`1.25x`, `2.0x`, `0.10x`) rot quickly; keep only the invariant ordering rule in any checklist and leave numeric multipliers in `docs/designs/`.

### 18. `[INFO]` Stale baseline table in `docs/DISTILLATION_GUIDE.md` §2
- **Reviewers:** `design_critic`, `codebase_details`
- **Location:** `docs/DISTILLATION_GUIDE.md` (lines 45–49)
- **Note:** Stale at commit `f7024a1` (`distilled=17`). Track separately from this distillation.

### 19. `[INFO]` Implicit baseline notations
- **Reviewers:** `comprehension`
- **Note:** Briefly clarify `X/Y` cap notation, `checked=196 entries=178` delta, why `CONTEXT_LEDGER.md` was rejected, reason for the `!` + backtick ban, and `desc_gt_500=2` context.

### 20. `[INFO]` Verified live baselines match disk
- **Reviewers:** `zoom_out`, `design_critic`, `codebase_details`
- **Note:** All baseline counts and script outputs listed in the Numeric-Drift Audit above match live disk at `14b76dc7c8b6307a1d1494ceb944d0bb2ab8a689`.

## Resolution Options

### Decision 1: `DISTILL_MANIFEST.json` provenance contract (`[BLOCKER]` #1)
- **Option A (Recommended):** Keep external PDF provenance in `docs/designs/token-economy-distillation.md` only (with SHA-256 digests + metadata); do not add a `DISTILL_MANIFEST.json` entry. Avoids `check_upstream_updates.py` changes, wasted API calls, and Step B3 violations.
- **Option B:** Add explicit local/offline support (e.g., `skip_online: true` or `source_type: "local"`) to `scripts/check_upstream_updates.py` and `docs/DISTILLATION_GUIDE.md`, then register `pdf-token-economy-optimization`.
- **Option C:** Register self-repo `source_repo` with `attached:` as drafted. Not recommended (wasted API calls, `IRRELEVANT_CHANGE` / `SOURCE_MISSING_OR_RATE_LIMITED`, Step B3 violation).

### Decision 2: `docs/checklists/token-economy.md` scope & length (`[MAJOR]` #2, #6)
- **Option A (Recommended):** Keep `docs/checklists/token-economy.md` to terse binary pass/fail checks (`<= 45–50L`); keep reference theory, decision matrix, anti-pattern table, and optional-tools catalog in `docs/designs/token-economy-distillation.md`.
- **Option B:** Fold 3–5 highest-value checks into existing lean checklists (`review-lean.md` 33L, `security-gate.md` 33L) and create no new checklist file.
- **Option C:** Ship the `<= 105L` hybrid checklist/reference report. Not recommended (>2x largest existing checklist).

### Decision 3: `templates/AGENTIGNORE.example` (`[MAJOR]` #3, `[MINOR]` #11)
- **Option A (Recommended):** Drop `templates/AGENTIGNORE.example` and keep the snippet inline in `docs/designs/token-economy-distillation.md`. Eliminates `CHECKLIST_FILES` and `10 -> 12` doc churn.
- **Option B:** Ship the file, note it is manual-only (no pack script consumes it), and derive the count dynamically from `CHECKLIST_FILES` in `scripts/install.sh --help`.
- **Option C:** Ship as drafted with manual count updates across 6 files. Not recommended.

### Decision 4: `docs/checklists/ui-review.md` (`[MAJOR]` #5)
- **Option A (Recommended):** Drop the `ui-review.md` edit; browser perception is runtime tooling, not a Phase 7 static diff-review check.
- **Option B:** Bump `max_lines` from `50` to `55` across all 5 shared `DISTILL_MANIFEST.json` entries and add the section cleanly.
- **Option C:** Fit into lines 49–50 with 0 headroom. Not recommended.

### Decision 5: Standing agent pointers (`[MINOR]` #13)
- **Option A (Recommended):** Keep pointers out of core agent prompts; load `token-economy.md` on demand when relevant.
- **Option B:** Add 1-line pointers only in `sdlc-qa.md` and `sdlc-review.md` (matching existing convention) and record byte/token overhead.
- **Option C:** Add `(when installed)` lines to all 4 core agents. Not recommended (taxes every session even with `--no-checklists`).

---

## Resolutions Applied (Draft v2)

User confirmed **Option A on Decisions 1–5** and requested resolving all remaining findings in `docs/designs/token-economy-distillation.md` (no edits to scripts, checklists, templates, manifests, or other docs yet).

| Finding | Resolution in Draft v2 |
| --- | --- |
| `[BLOCKER]` #1 (`DISTILL_MANIFEST.json` contract) | **Decision 1 — Option A:** No `DISTILL_MANIFEST.json` entry; no `scripts/check_upstream_updates.py` edits. Corrected `--online` behavior (`IRRELEVANT_CHANGE` / `SOURCE_MISSING_OR_RATE_LIMITED`, not `DRIFT_RELEVANT`). |
| `[MAJOR]` #2 (`token-economy.md` 105L bloat) | **Decision 2 — Option A:** Trimmed to `<= 45L` target (`<= 50L` hard cap) of terse binary pass/fail checks only; reference matrix, diagnostics, volatile TTL multipliers, and optional tools moved to §7 (not installed). |
| `[MAJOR]` #3 (`AGENTIGNORE.example` YAGNI) | **Decision 3 — Option A:** Dropped `templates/AGENTIGNORE.example`; snippet kept inline in §7.4 with lockfile/manifest caveat. `CHECKLIST_FILES` moves `10 -> 11`. |
| `[MAJOR]` #4 (Cross-flag install deps) | Added §2 table listing exact files in `--include-scripts` (6), `--include-checklists` (10 -> 11), and `--include-hooks` (2); required `(when installed)` / `(pack repo only, if present)` qualifiers. |
| `[MAJOR]` #5 (`ui-review.md` 48/50L) | **Decision 4 — Option A:** Dropped `docs/checklists/ui-review.md` edit (`48/50L` and 5 shared manifest entries untouched). |
| `[MAJOR]` #6 (Duplicated docs / tool catalog) | Split pack scripts vs. target-project CI gates; linked canonical docs; moved optional 10-tool catalog to §7.5. |
| `[MAJOR]` #7 (Unreproducible PDF provenance) | Added Source Provenance table with filenames, page counts, dedupe note, and explicit `"unarchived local attachment — hash pending"` (PDFs absent from workspace/`$TMPDIR`). |
| `[MAJOR]` #8 (Undefined `CCR` & 6 invariants) | Defined `CCR` (`Compress-Cache-Retrieve`) and listed all 6 non-negotiable compaction invariants inline. |
| `[MAJOR]` #9 (`17` repo files vs `CHECKLIST_FILES`) | Added §2 table listing all 10 current `CHECKLIST_FILES` entries (+ `token-economy.md` -> 11) and all 7 excluded templates. |
| `[MINOR]` #10 & #11 (`README.md` & dynamic `--help`) | Listed all 7 `README.md` locations (`25, 26, 69, 74, 308–317, 399, 434`) adjusted for Option A (`25`, `399`, `434` stay unchanged); specified dynamic count in `scripts/install.sh:123` (`set -- $CHECKLIST_FILES; echo $#`). |
| `[MINOR]` #12 (Doc sprawl) | Dropped edits to `docs/CONTROL_PLANES.md` and `docs/HARNESS_COMPATIBILITY.md`. |
| `[MINOR]` #13 (Standing agent pointers) | **Decision 5 — Option A:** Dropped all 4 `.opencode/agents/sdlc-*.md` edits (`0` standing tokens); kept `templates/SUBAGENT_BRIEF.md` (`25 -> 27/35L`, `~160–220 B` / `~40–55` tokens, lazy on delegation). |
| `[MINOR]` #14 (`--self-test` omitted) | Added `check_upstream_updates.py --self-test` as optional sanity check in §6 (with `--offline` and `--provenance` run separately). |
| `[MINOR]` #15 (`validate_skills.py` shell-block scope) | Clarified `validate_skills.py` scans only `.opencode/commands/sdlc*.md:242` and `aliases/*/ALIAS.md:389`; added explicit Python/grep check in §6. |
| `[MINOR]` #16, `[INFO]` #17–#19 | Defined Stage 0–5, OpenCode/EGM, `X/Y`, `checked=196 entries=178`, `desc_gt_500=2`, `!` + backtick ban, binary/PDF byte-size warning, smoke-test flags; moved volatile TTL multipliers to §7.1; noted `docs/DISTILLATION_GUIDE.md` §2 stale table (`f7024a1`) as out of scope. |

## Draft v2 Re-Check Verdicts (1-Wave Read-Only Verification)

| Reviewer | Verdict | Notes |
| --- | --- | --- |
| `design_critic` | **`PASS`** | `[BLOCKER]` #1, `[MAJOR]` #2–#9, and `[MINOR]` #10–#16 all verified resolved with zero remaining gaps. Stage 4 note: wrap `set -- $CHECKLIST_FILES; echo $#` in `$(...)` inside `scripts/install.sh:123` so outer positional args are not overwritten. |
| `codebase_details` | **`PASS_WITH_CHANGES`** | All `SCRIPT_FILES` (6), `CHECKLIST_FILES` (10), `HOOK_FILES` (2), 7 excluded templates, `README.md` counts, `SUBAGENT_BRIEF.md` (`25/35`), `docs/USER_GUIDE.md:12`, and `check_upstream_updates.py:422-426` mutually exclusive flags verified exact. Three nit citation fixes applied directly to Draft v2: `README.md` bullets span `311–320` (heading at `308`), `scripts/validate_skills.py` alias `!` + backtick check is at line `428`, and `AGENT_INSTALL.md:30` has 2 occurrences of `10 checklists/templates`. |

**Draft v2 Status:** Ready for human approval to proceed to **Stage 3 (`writing-plans`)**.
