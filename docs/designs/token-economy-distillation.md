# Design Spec: Token Economy & Context Optimization Distillation (Draft v2)

- **Status:** Draft v2 (revised per `egm-resolve` after Stage 2 Goldfish review; awaiting re-check / Stage 3 approval)
- **Base commit:** `14b76dc7c8b6307a1d1494ceb944d0bb2ab8a689` (`main`)
- **Review report:** [docs/reviews/token-economy-distillation-3b.md](../reviews/token-economy-distillation-3b.md)
- **Provenance rule:** All quantitative figures drawn from the source PDFs are labeled **report-cited figures**, not repo-verified benchmarks. Because the source PDFs are unarchived local attachments (not external Git repos), provenance lives in this document only — **no** `DISTILL_MANIFEST.json` entry is added and `scripts/check_upstream_updates.py` is **not** modified.

## Source Provenance (Unarchived Local Inputs)

| Source Filename | Pages | Status | Author / Date / URL | SHA-256 |
| --- | --- | --- | --- | --- |
| `Agentic Coding Token Optimization.pdf` | 14 pp. | Primary source (7-pillar report, Comparative Decision Matrix, Reference Blueprints, Anti-Pattern Catalog) | Not recorded in attachment | Unarchived local attachment — hash pending |
| `Agentic Token Optimization Prompt Research (1).pdf` | 11 pp. | Secondary source (overview + Works Cited) | Not recorded in attachment | Unarchived local attachment — hash pending |
| `Agentic Token Optimization Prompt Research.pdf` | 9 pp. | Excluded duplicate of `(1)` without Works Cited | Not recorded in attachment | Unarchived local attachment — hash pending |

> If the original PDFs are located locally in a future session, record their exact `sha256sum` digests here.

## Terminology & Stage Definitions

- **Stage 0–5 (spec/review workflow):** Stage 0 = live-disk audit before drafting; Stage 1 = draft design spec (`docs/designs/`); Stage 2 = zero-context Goldfish review + `egm-resolve` (`docs/reviews/`); Stage 3 = implementation plan (`plans/`); Stage 4 = scoped implementation; Stage 5 = verification & handoff.
- **OpenCode / EGM:** `OpenCode` is the host CLI harness with `17` agents (`11 sdlc-*` phase owners + `6 egm-*` Goldfish review wrappers) and `81` slash commands (`25` primary `/sdlc*` + `56` numbered aliases). `EGM` = Elephant-Goldfish Model (persistent Elephant resolver + fresh-context read-only Goldfish reviewers).
- **`X/Y` line-cap notation:** `current lines / max line cap` (e.g., `25/35` means 25 live lines, capped at 35).
- **`CCR` (Compress-Cache-Retrieve):** Pattern of compressing/caching verbose tool output behind a short pointer so the agent retrieves raw slices only when needed. Caveats: cache TTL expiry breaks later retrieval, and local HTTP viewers can hit browser CORS restrictions.
- **6 non-negotiable compaction invariants** (must survive every context compaction using existing artifacts — `scripts/handoff.py`, `plans/`, `docs/designs/`, `CONSTRAINTS.md`):
  1. Exact modified file paths.
  2. Active module/parameter signatures in scope.
  3. Active unresolved errors and stack traces.
  4. Active architectural and domain constraints.
  5. Pending uncompleted tasks.
  6. Stated operational constraints (env limits, permissions, retry caps).
- **Binary/PDF byte-size routing warning:** Before passing binary/PDF/image files to a small/fast model, check byte size; large attachments (`> ~1 MB` or multi-page dense PDFs — verify host limit) should be parsed to text/slices or routed to a vision-capable/larger model rather than re-sent raw on every turn.
- **`!` + backtick ban:** Markdown command files must not contain render-time shell blocks (`!` followed by backticks) because compatible hosts execute them as shell input.

---

## 1. Stage 0 Audit Findings (Live Disk at `14b76dc`)

| Check | Live Result | Design Impact |
| --- | --- | --- |
| `docs/checklists/` (6 files) | `digital-twin.md` (`27/45`), `review-lean.md` (`33/35`), `security-gate.md` (`33/70`), `ui-craft.md` (`27/50`), `ui-native.md` (`50/50`), `ui-review.md` (`48/50`) | Add 1 lean checklist: `docs/checklists/token-economy.md` (`<= 45L` target, `<= 50L` hard cap). Leave `ui-review.md` untouched (`48/50`). |
| `templates/` (11 files) | `SUBAGENT_BRIEF.md` (`25/35`), `SPEC-DELTA.md` (`32/35`), `TICKET.md` (`59`), `MERGE_EVIDENCE.md` (`92`), plus 7 excluded templates (`ADR.md`, `DRIFT_REPORT.md`, `GLOSSARY.md`, `POSTMORTEM.md`, `RELEASE_PLAN.md`, `SPEC.md`, `feature_list.json`) | Edit `SUBAGENT_BRIEF.md` (`25 -> 27/35`). No new template file (`templates/` stays `11`). |
| `scripts/install.sh:59-61` | Hardcoded `SCRIPT_FILES` (6), `CHECKLIST_FILES` (10), `HOOK_FILES` (2) | Add `docs/checklists/token-economy.md` to `CHECKLIST_FILES` (`10 -> 11`). Compute `--help` count dynamically (`set -- $CHECKLIST_FILES; echo $#`). |
| `scripts/check_upstream_updates.py` | `validate_distill_entries()` requires `https://` `source_repo`, 40-char lowercase hex `source_sha`, `update_policy: "human-triage"`, `YYYY-MM-DD` `last_reviewed`, non-empty lists, and live lines `<= max_lines`. In `--online`, `evaluate_entries()` has no self-repo/manual-only guard and calls `git ls-remote` + GitHub Compare; non-matching `attached:` paths return `IRRELEVANT_CHANGE` (`drift_found=false`) unless private/unreachable/rate-limited (`SOURCE_MISSING_OR_RATE_LIMITED`, `drift_found=true`). | Do **not** register local PDFs in `DISTILL_MANIFEST.json` (`distilled` stays `22`). Avoids wasted API calls and Step B3 violations. |
| `scripts/prove_run.py` (`128L`) | Already writes redacted `0600` logs to `$TMPDIR/sdlc-proofs/*.log` and emits 1-line summary stdout | Keep untouched — no gap. |
| `AGENTS.md` / `sdlc-auto-route/SKILL.md` | `130/145` lines / `58/120` lines | Keep both untouched (`0` lines added). |
| `.opencode/agents/sdlc-*.md` | 11 phase-owner agents | Keep untouched (`0` standing tokens added). |
| Vendored integrity | `checked=196 entries=178 errors=0` (some manifest entries map to multiple destination paths, e.g., `196` dest checks across `178` entries), `distill_entries=22` | Zero edits to `.agents/skills/`, `.agents/rules/`, `.opencode/commands/addyosmani/`, `vendor/`, or `VENDOR_MANIFEST.json`. |
| `CONTEXT_LEDGER.md` | Rejected in `DISTILL_MANIFEST.json:150` and `docs/DISTILLATION_GUIDE.md:29` | Do not create `CONTEXT_LEDGER.md`; existing artifacts own durable state. |
| `docs/DISTILLATION_GUIDE.md` §2 | Stale baseline table from `f7024a1` (`distilled=17`, `ui-native.md` `42/50L`, `review-lean.md` `30/35L`) | **Out of scope** for this distillation; track separately if refreshed. |

---

## 2. Target-Install Flag Inventory & `CHECKLIST_FILES` Split

Source: `scripts/install.sh:59-61`.

| Install Flag | Files Shipped | Count |
| --- | --- | --- |
| `--include-scripts` | `scripts/check_protected_diff.py` (protected path/manifest/test-skip diff guard), `scripts/sanitize_untrusted.py` (prompt-injection sanitizer), `scripts/check_verify_drift.py` (verifier `sync_commit` drift check), `scripts/check_careful.py` (destructive CLI command guard), `scripts/prove_run.py` (redacted `0600` log runner + 1-line stdout), `scripts/handoff.py` (branch baton & transition gate) | `6` (unchanged) |
| `--include-checklists` | `docs/checklists/security-gate.md`, `ui-review.md`, `ui-native.md`, `ui-craft.md`, `review-lean.md`, `digital-twin.md`, **+ `token-economy.md`**, `templates/SPEC-DELTA.md`, `templates/SUBAGENT_BRIEF.md`, `templates/TICKET.md`, `templates/MERGE_EVIDENCE.md` | `10 -> 11` |
| `--include-hooks` | `.githooks/pre-commit`, `.githooks/pre-push` | `2` (unchanged) |

**Why repo has `6 + 11 = 17` files while `CHECKLIST_FILES` is `10` (becoming `11`):** the other **7 templates** stay in the pack repo's `templates/` directory (not bundled under `--include-checklists`): `ADR.md`, `DRIFT_REPORT.md`, `GLOSSARY.md`, `POSTMORTEM.md`, `RELEASE_PLAN.md`, `SPEC.md`, and `feature_list.json`.

**Cross-flag completeness rule:** Inside `docs/checklists/token-economy.md`, qualify any reference to scripts from `--include-scripts`, hooks from `--include-hooks`, or `docs/designs/token-economy-distillation.md` with `(when installed)` or `(pack repo only, if present)` so the checklist stays self-contained under `--include-checklists --no-scripts --no-hooks`.

---

## 3. Keep / Adapt / Reject Trace

| PDF Concept | Decision | Destination |
| --- | --- | --- |
| 1. Local Metric Trap vs. Total Tokens-Per-Task (lossless noise pruning vs. destructive truncation; 33–99% raw stdout vs. ~3–4% end-to-end cost reduction cited) | **KEEP (terse rule)** | `docs/checklists/token-economy.md` (binary check only; cited percentages stay in §7 below) |
| 2. Prompt Caching Topology (5-layer static-to-ephemeral order; ban dynamic timestamps, tool reordering, 1-by-1 sliding window) | **KEEP (invariant only)** | `docs/checklists/token-economy.md` (volatile TTL multipliers `1.25x`/`2.0x`/`0.10x` kept in §7 below only) |
| 3. Surgical Codebase Exploration ("locate before reading"; search/symbol map -> targeted line-range reads) | **KEEP** | `docs/checklists/token-economy.md` |
| 4. Compaction Timing (50–60% trigger vs. 90%+ loss), Observation Masking (`$TMPDIR/sdlc-proofs/*.log` pointer), 6 invariants, `CCR` caveats | **ADAPT** | `docs/checklists/token-economy.md` (replaces rejected `CONTEXT_LEDGER.md`) |
| 5. Lazy MCP loading & A11y-tree vs. raw-DOM perception (canvas, closed shadow DOM, cross-origin iframe, pure CSS styling) | **KEEP (1–2 bullets)** | `docs/checklists/token-economy.md` only (`docs/checklists/ui-review.md` untouched) |
| 6. Ephemeral Subagent compact-return + 2x-identical-failing-call escalation + binary/PDF size warning | **KEEP** | `templates/SUBAGENT_BRIEF.md` (`+2` lines) + `docs/checklists/token-economy.md` |
| 7. Zero-token guardrails | **SPLIT** | In `token-economy.md`: separate (a) pack `--include-scripts` / `--include-hooks` `(when installed)` vs. (b) target-project CI gates (strict typecheck, AST/stub lint, assertion-count >= baseline). Link to `README.md` / `AGENTS.md` instead of re-documenting scripts. |
| 8. Comparative Decision Matrix (6 cols) | **REFERENCE ONLY** | §7 below (not in installed checklist) |
| 9. Exploration-only ignore snippet (`AGENTIGNORE.example`) | **INLINE ONLY** | §7 below (no new template file; explicit caveat not to exclude lockfiles/manifests from security/diff/`check_protected_diff.py`) |
| 10. 5-row Anti-Pattern Diagnostic Table | **REFERENCE ONLY** | §7 below (not in installed checklist) |
| Optional ecosystem tools (10 tools) | **REFERENCE ONLY** | §7 below with role & bypass-fallback caveat; zero mandatory deps |
| `CONTEXT_LEDGER.md` | **REJECT** | PDF proposed a standalone ledger file; rejected because `AGENTS.md`, `CONSTRAINTS.md`, `GLOSSARY.md`, `docs/adr/`, `plans/`, `docs/designs/`, and `scripts/handoff.py` own durable state |
| Mandatory 4-minute keep-alive pings | **REJECT** | Cost/battery tradeoff; unsuitable on mobile/Termux |
| Broken `eval "$cmd"` bash test wrapper (PDF pp. 10–11) | **REJECT** | Unsafe shell `eval`; `scripts/prove_run.py` already exists (`shell=False`, redacted `0600` log) |
| Volatile/OCR-corrupted model benchmark tables | **REJECT** | Rapidly stale (`Claude 3.5/3.7`, `GPT-40`, `DeepSeek V4.1 Flash`, `GLM-5.3-Flash`) |
| New commands, agents, `DISTILL_MANIFEST.json` entry, or doc sprawl | **REJECT** | Keep OpenCode `25+56=81`, agents `11+6=17`, `DISTILL_MANIFEST.json` `22`, `ui-review.md` `48/50`, `sdlc-*.md` untouched, `CONTROL_PLANES.md` & `HARNESS_COMPATIBILITY.md` untouched |

---

## 4. Target Files & Line/Token Budgets (Draft v2 — Minimal Footprint)

| File | Action | Target Lines | Overhead / Cap | Notes |
| --- | --- | --- | --- | --- |
| `docs/checklists/token-economy.md` | **Create** | `<= 45` | `<= 50` hard cap (lazy-loaded only) | Terse binary pass/fail checks only; `(when installed)` qualifiers on cross-flag refs |
| `templates/SUBAGENT_BRIEF.md` | **Edit** | `27` (was `25`) | `35` cap (`~160–220 B` / `~40–55` tokens, lazy on delegation only) | Add compact-return & 2x-duplicate-call escalation lines |
| `scripts/install.sh` | **Edit** | 2 lines | n/a | Append `docs/checklists/token-economy.md` to `CHECKLIST_FILES` (line 60); compute `--help` count dynamically in a subshell (line 123: `$(set -- $CHECKLIST_FILES; echo $#)`) |
| `README.md` | **Edit** | 5–6 lines across 7 checked locations | n/a | Line `25`: keep `**11**` templates; line `26`: checklists `6 -> 7`; line `69`: `10 -> 11`; line `74`: `**10** -> **11**` + append `token-economy.md`; lines `311–320`: add 1 bullet for `docs/checklists/token-economy.md` (under `### 5.` at line `308`); lines `399` & `434`: keep `22` Track B distillations (unchanged) |
| `docs/USER_GUIDE.md` | **Edit** | 1 line | n/a | Line `12`: `10 -> 11 checklists/templates` |
| `AGENT_INSTALL.md` | **Edit** | 1 line (2 occurrences) | n/a | Line `30`: update both occurrences of `10 checklists/templates` -> `11 checklists/templates` (`full` and `recommended`) |

**Unchanged:** `AGENTS.md` (`130/145`), `.opencode/skills/sdlc-auto-route/SKILL.md` (`58/120`), `docs/checklists/ui-review.md` (`48/50`), all `.opencode/agents/sdlc-*.md` (`0` standing tokens added), `docs/CONTROL_PLANES.md`, `docs/HARNESS_COMPATIBILITY.md`, `scripts/prove_run.py`, `scripts/check_upstream_updates.py`, `DISTILL_MANIFEST.json` (`22`), `VENDOR_MANIFEST.json`, `aliases/sdlc-*/ALIAS.md`, all vendored files.

---

## 5. Target-Repo Install Behavior & Completeness

- `--include-checklists` copies all **11** files (including `docs/checklists/token-economy.md`).
- No maintainer-only files (`VENDOR_MANIFEST.json`, `DISTILL_MANIFEST.json`, `scripts/sync_vendor.py`, `scripts/check_upstream_updates.py`, `docs/DISTILLATION_GUIDE.md`, `aliases/`, `data/harnesses.json`) enter target repos.
- `docs/checklists/token-economy.md` qualifies cross-flag references (`--include-scripts`, `--include-hooks`, `docs/designs/`) with `(when installed)` or `(pack repo only, if present)`.
- Zero `!` + backtick shell blocks inside any created/edited Markdown file (verified by an explicit grep/Python check in §6 because `scripts/validate_skills.py` scans only `.opencode/commands/sdlc*.md:242` and `aliases/*/ALIAS.md:428`).

---

## 6. Verification Plan (Stage 5)

1. `wc -l AGENTS.md .opencode/skills/sdlc-auto-route/SKILL.md docs/checklists/token-economy.md templates/SUBAGENT_BRIEF.md` (`<= 145`, `<= 120`, `<= 50`, `<= 35`).
2. `python3 scripts/validate_skills.py` (expect `errors=0`, `desc_gt_500=2` — 2 pre-existing upstream descriptions > 500 chars).
3. Run separately (mutually exclusive flags):
   - `python3 scripts/check_upstream_updates.py --offline --track all` (`distilled=22`)
   - `python3 scripts/check_upstream_updates.py --provenance`
   - Optional sanity check: `python3 scripts/check_upstream_updates.py --self-test`
4. `./scripts/local-ci.sh`.
5. `./scripts/check_clean_profile.sh --check` (asserts `sdlc_agents=11`, `egm_subagents=6`, `sdlc_commands=25`, `aliases=56`).
6. `python3 scripts/verify_vendor_integrity.py` (`checked=196 entries=178 errors=0`).
7. `sh -n scripts/install.sh`, `dash -n scripts/install.sh` (if installed), CRLF check.
8. Explicit `!` + backtick shell-block check (Python/grep) on `docs/checklists/token-economy.md` and `templates/SUBAGENT_BRIEF.md`.
9. `$TMPDIR` install smoke tests (removed after verifying):
   - `--harness antigravity --skill-tier standard` (solo Antigravity adapter, pruned `standard` skill tier)
   - `--harness opencode,claude,antigravity,dsh --preset full --link-skills` (multi-harness full preset with POSIX `.claude/skills` symlink; also checks `--check-upgrade` stamp cleanliness)
10. Grep confirmation: zero `CONTEXT_LEDGER.md` creation, zero `eval "$cmd"` snippets, zero hardcoded model rosters, zero edits to vendored paths via `git status --short`.

---

## 7. Pack-Repo Reference Appendix (Not Installed by `--include-checklists`)

### 7.1 Provider TTL Break-Even Examples *(report-cited figures — verify live)*
- Primary PDF Table 1 cites provider-specific cache economics: Anthropic-style 5-minute write `~1.25x` (break-even `>= 1` read), 1-hour write `~2.0x` (break-even `>= 2` reads), cache read `~0.10x`; OpenAI and Google differ with no write surcharge / standard input pricing.
- Local Metric Trap cited figure: `33–99%` raw stdout reduction often translates to `~3–4%` end-to-end task cost reduction unless prompt cache stability and turn count are controlled.
- Only the invariant rule (5-layer static-to-ephemeral ordering; avoid dynamic timestamps, tool reordering, 1-by-1 sliding window) belongs in `docs/checklists/token-economy.md`.

### 7.2 Comparative Decision Matrix *(report-cited estimates)*

| Technique | Complexity | Reported Token Impact | Cache Compatibility | Regression Risk | Pack Owner |
| --- | --- | --- | --- | --- | --- |
| Static-to-ephemeral prompt order | Low | High on repeated turns | High | Low | `token-economy.md` |
| Locate-before-reading slices | Low | High on large repos | High | Low | `token-economy.md` |
| Observation masking (`prove_run.py` log pointer) | Low | Moderate–High on noisy tests | High | Low | `scripts/prove_run.py` |
| 50–60% compaction w/ 6 invariants | Medium | High on long sessions | Medium | Medium | `token-economy.md` / `handoff.py` |
| Ephemeral subagent + 2x-duplicate escalation | Low | Moderate–High on loops | High | Low | `templates/SUBAGENT_BRIEF.md` |
| Lazy MCP schema loading | Medium | Moderate on large toolsets | High | Low | `token-economy.md` |
| A11y tree over raw DOM | Medium | High on web UI inspection | High | Medium (blindspots) | `token-economy.md` |

### 7.3 5-Row Anti-Pattern Diagnostic Table

| Anti-Pattern | Symptom / Definition | Fix |
| --- | --- | --- |
| Sliding-Window Cache Miss | Dropping oldest turn 1-by-1 invalidates prefix cache every turn | Batch compaction at 50–60% with preserved static prefix |
| Subagent Infinite Looping | Repeating the same failing tool call >2x on a cheap/fast model | Abort on 2nd identical failure; escalate or report blocker |
| Ghost Token Hallucination | Acting on truncated/masked stdout without inspecting the saved log | Open `$TMPDIR/sdlc-proofs/*.log` slice before claiming pass/fail |
| UI Coordinate Blindness | Relying solely on A11y tree for canvas, closed shadow DOM, cross-origin iframe, or pure CSS | Pair with targeted screenshot/bbox/contrast check |
| Slop Debt Override | Silencing lint/typecheck/tests or bypassing guards to save tokens | Keep deterministic CI & `check_protected_diff.py` non-negotiable |

### 7.4 Exploration-Only Ignore Snippet (inline reference — no `templates/AGENTIGNORE.example`)

> **Caveat:** Exploration/AST-mapping noise exclusion **only**. Never exclude lockfiles, build manifests, CI workflows, or security-relevant files from security scans, diffs, or `scripts/check_protected_diff.py`. No pack script reads `.agentignore` automatically; copy patterns into your tool's ignore config manually.

```text
node_modules/
dist/
build/
.next/
coverage/
*.min.js
*.min.css
*.map
*.lock
```

*(Keep lockfiles visible to diff/security checks even if excluded from AST search.)*

### 7.5 Optional Ecosystem Tools *(zero mandatory dependencies; always keep raw/bypass fallback)*

| Category | Optional Tool(s) | Bypass / Fallback Rule |
| --- | --- | --- |
| Shell output compressor | `rtk` | Rerun raw on truncated/garbled output or exit-code mismatch |
| Model router / proxy | `OmniRoute`, `9Router`, `FreeLLMAPI` | Escalate to stronger model after 2x identical failing calls |
| Prompt/context compression | `Headroom`, `Caveman Engine`, `LLMLingua` | Preserve exact code, paths, errors, and constraints verbatim |
| Browser/UI agent | `Stagehand` | Fall back to programmatic bbox/contrast or screenshot on blindspots |
| Repo map / symbol indexer | `repo-mapper`, `jCodeMunch` | Fall back to targeted grep + line-range reads if index is stale |

---

## Detailed Implementation Plan (Wait for Stage 3 Approval)

1. Create `docs/checklists/token-economy.md` (`<= 45L` target, `<= 50L` hard cap; terse binary pass/fail checks only; `(when installed)` qualifiers on cross-flag refs).
2. Edit `templates/SUBAGENT_BRIEF.md` (`25 -> 27/35L`; compact-return + 2x-duplicate-call escalation).
3. Edit `scripts/install.sh` (append `docs/checklists/token-economy.md` to `CHECKLIST_FILES` line 60; dynamic `--help` count at line 123).
4. Sync counts in `README.md` (lines `26, 69, 74, 311–320`; keep `25`, `399`, `434` unchanged), `docs/USER_GUIDE.md:12`, and `AGENT_INSTALL.md:30` (both occurrences).
5. Run the §6 verification suite, including `$TMPDIR` smoke tests and cleanup.
