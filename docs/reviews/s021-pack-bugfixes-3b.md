# Design Review (Phase 3b): `s021-pack-bugfixes`

- **Target:** `docs/designs/s021-pack-bugfixes.md`
- **Sizing:** Targeted **1×2** zero-context Goldfish review per `egm-lite` (small 4-bug patch; not full 3a/3b waves).
- **Reviewers (parallel wave of 2, read-only, zero author rationale):**
  - `egm-design` (`vendor/agents/egm/design_critic.md`) — completed
  - `egm-codebase-details` (`vendor/agents/egm/codebase_details.md`) — completed
- **Totals (deduplicated):** `0` Blocker | `6` Major | `5` Nit

## Post-Review Audit Checks

1. **`COMMAND_TO_PHASE` (`scripts/handoff.py:1029-1055`):** Contains 18 legacy phase commands plus `ALIAS_PROGRESSION`. Router/help commands (`/sdlc`, `/sdlc-fast`, `/sdlc-full`, `/sdlc-standard`, `/sdlc-high-assurance`, `/sdlc-help`, `/sdlc-tutor`) are **absent**, so they cannot erroneously advance `active_phase`.
2. **Test `(b)` example (`docs/designs/s021-pack-bugfixes.md:30`):** Reads `release --complete 4 --next /sdlc-review (without /)`. Fixing to `--phase 6 --complete 6 --next sdlc-review` (actually omitting leading `/` and using the valid `6 → sdlc-review` transition, not `4 → sdlc-review`).
3. **Live alias caps (baseline before edits):**
   - `aliases/sdlc-3b-3/ALIAS.md`: `1466/2560` bytes, `description` `64/100` chars, keys `['description', 'name']`
   - `aliases/sdlc-3b/ALIAS.md`: `1454/2560` bytes, `description` `59/100` chars, keys `['description', 'name']`
   - `aliases/sdlc-1-1/ALIAS.md`: `1430/2560` bytes, `description` `68/100` chars, keys `['description', 'name']`
4. **Vendored path cleanliness (`git status --short`):** Only `?? docs/designs/s021-pack-bugfixes.md` (zero edits to source scripts, `aliases/`, docs, or vendored paths).

## Findings & Proposed Resolutions

### Major (6)

1. **`fresh_review_required` clearing claim overstates `314b66c`** (`egm-design #1`, `egm-codebase-details #1`)
   - **Location:** `docs/designs/s021-pack-bugfixes.md:28-30` vs `scripts/handoff.py:741-742`.
   - **Issue:** `elif args.phase is not None and target_phase not in ("3b", "7"): fresh_review_required = False` still clears `fresh_review_required` when `--phase 3` is passed with `--next /sdlc-design-review` (without `--fresh-review`), even though `final_active_phase` advances to `"3b"`.
   - **Proposed resolution:** State exact `314b66c` invariant (`review_completed` and `next_stays_in_review and next_alias is not None`) and decide: also persist `fresh_review_required = True` when `final_active_phase in ("3b", "7")` (or keep line 741 excluding `next_base in ("3b", "7")`) so the baton JSON matches `cmd_next()`.

2. **`/sdlc-blast-radius`, `review_completed` flip, and `review_already_done` precedence unspecified** (`egm-design #2`, `egm-codebase-details #3`)
   - **Location:** `docs/designs/s021-pack-bugfixes.md:28-31` vs `scripts/handoff.py:731,1045,1195`.
   - **Issue:** (a) `/sdlc-blast-radius` maps to phase `"7"` in `COMMAND_TO_PHASE` but is omitted from `FRESH_REVIEW_TARGETS` without rationale; (b) `release --phase 3b --complete 3b --next /sdlc-design-review` changes `next_base` from `None` to `"3b"`, flipping `review_completed` from `True` to `False`; (c) OR-ing `next_needs_fresh` into `fresh_session` overrides `review_already_done` if a completed `3b`/`7` baton still holds a review `next_command`.
   - **Proposed resolution:** Explicitly exclude `/sdlc-blast-radius` (read-only analysis command, not the fresh-session code review gate) unless desired otherwise; confirm the `review_completed` flip is intentional (staying on review must not clear `fresh_review_required`); confirm `next_needs_fresh` takes precedence over `review_already_done` when `next_command` explicitly targets a review command.

3. **Test `(b)` slash typo & invalid `4 → sdlc-review` transition; test `(c)` overlap** (`egm-design #3`, `egm-codebase-details #4`)
   - **Location:** `docs/designs/s021-pack-bugfixes.md:30-32` vs `scripts/handoff.py:2025-2029`.
   - **Issue:** Regression `(b)` writes `--next /sdlc-review (without /)` and omits `--phase` (plus uses `4 → sdlc-review` instead of `6 → sdlc-review`). Regression `(c)` repeats existing `10c` (`7-2 -> 8-1`) without covering `3b` or legacy-command exit.
   - **Proposed resolution:** Fix `(b)` to `release --phase 6 --complete 6 --next sdlc-review` (with TDD/QA receipts or skip reason) and scope `(c)` to `3b` and legacy `/sdlc-design-review` / `/sdlc-review` exit without `--complete`.

4. **`5-key frontmatter` phrasing inaccurate** (`egm-design #4`)
   - **Location:** `docs/designs/s021-pack-bugfixes.md:31-33` vs `scripts/validate_skills.py:403`.
   - **Issue:** `allowed_alias_keys` (`name`, `description`, `compatibility`, `metadata`, `allowed-tools`) is an allowlist, not 5 required keys; live `ALIAS.md` files use only `name` and `description`.
   - **Proposed resolution:** Reword to *"allowed frontmatter keys only (`name`, `description`, `compatibility`, `metadata`, `allowed-tools`)"*.

5. **Wave 3 doc phrases & missing `max_parallel == 1` regression assertion** (`egm-design #5`)
   - **Location:** `docs/designs/s021-pack-bugfixes.md:33-37,44-45`, `docs/AGENT_GUIDE.md:98`, `docs/HARNESS_COMPATIBILITY.md:69`.
   - **Issue:** Updating only "Wave 3 wording" leaves `"(wait for both in a wave before launching the next)"` in `AGENT_GUIDE.md:98` and `"(\`2 + 2 + 2\`)"` in `HARNESS_COMPATIBILITY.md:69` inaccurate. Section 3 also lacks a deterministic assertion locking `aliases/manifest.json` `sdlc-3b-3.max_parallel == 1`.
   - **Proposed resolution:** Explicitly update both phrases and add `max_parallel == 1` check for `sdlc-3b-3` in `scripts/export_harnesses.py --self-test`.

6. **Drifted `d_ok8` / `d_3b` line citations** (`egm-codebase-details #2`)
   - **Location:** `docs/designs/s021-pack-bugfixes.md:15` vs `scripts/handoff.py:1771-1772,1806-1807`.
   - **Issue:** Spec cites `d_ok8:1785` and `d_3b:1820`; actual lines are `1771-1772` and `1806-1807`.
   - **Proposed resolution:** Update line citations in spec.

### Nit (5)

1. **Minor line-number drifts** (`egm-design #6`, `egm-codebase-details #5`): Update `handoff.py` (`719-723`, `726-734`, `746-754`, `999-1010`, `1029-1055`, `1193-1203`), `validate_skills.py` (`387-455`), `aliases/manifest.json` (`434-452`), `sanitize_untrusted.py` (`36-41`).
2. **`sanitize_untrusted.py --check` exit `1` note** (`egm-design #7`): Note that `--check` exits `1` when hidden markup is found (expected detection), and optionally deduplicate the repeated fresh-session sentence in `aliases/sdlc-3b/ALIAS.md:11`.
3. **`$ARGUMENTS only` phrasing** (`egm-codebase-details #6`): `validate_skills.py:430` checks `if "$0" in text or "$1" in text:`, not a strict single-token rule.
4. **Latent `cmd_next()` missing-slash lookup** (`egm-codebase-details #7`): `scripts/handoff.py:1190` calls `COMMAND_TO_PHASE.get(baton_next.split()[0], "1")` without prepending `/` (only matters if `active_phase` is missing and `next_command` lacks `/`).
5. **Note on `sdlc-3b-3` description:** Keep updated description well under `100` chars and file size well under `2560` bytes.

## Verified Accurate (No Finding)

- `aliases/sdlc-3b-3/ALIAS.md:3,11`, `aliases/sdlc-3b/ALIAS.md:11-12`, `aliases/sdlc-1-1/ALIAS.md:11-12` match spec.
- `scripts/sanitize_untrusted.py:36-41` defaults to stdin with `--path`/`--out`/`--check`.
- `docs/AGENT_GUIDE.md:98`, `docs/HARNESS_COMPATIBILITY.md:69`, `README.md:304` are the only live pack docs with parallel Wave 3 wording.
- `scripts/validate_skills.py` has no restriction on `max_parallel` or `subagent_wave`; `scripts/export_harnesses.py` does not reference either field.
- `0` existing `--self-test` assertions require `Fresh session: no` on intra-phase `3b-2..3b-4` or `7-2..7-3`.

## Resolution Log (`egm-resolve`)

Status: resolved (`6` Major accepted, `5` Nit accepted, `0` contested, `0` remaining)

- **M1 (PROPOSE FIX → applied):** Updated spec to state exact `314b66c` invariant and **Decision 1** (`final_active_phase in ("3b", "7")` persists `fresh_review_required = True`; valid `--complete 3b`/`7` exits still clear to `False`).
- **M2 (PROPOSE FIX → applied):** **Decision 2** includes `/sdlc-blast-radius` in `FRESH_REVIEW_TARGETS` alongside `sdlc-7b`; confirmed intentional `review_completed=False` when staying on review and `next_needs_fresh` precedence over `review_already_done`.
- **M3 (PROPOSE FIX → applied):** Fixed test `(b)` to `--phase 6 --complete 6 --next sdlc-review` (no leading `/`) and scoped `(c)` to `3b` and legacy review exits without `--complete`.
- **M4 (PROPOSE FIX → applied):** Reworded `5-key frontmatter` to allowed frontmatter keys only (`name`, `description`, `compatibility`, `metadata`, `allowed-tools`).
- **M5 (PROPOSE FIX → applied):** Explicitly scoped `"wait for both"` (`AGENT_GUIDE.md:98`) and `"(2 + 2 + 2)"` (`HARNESS_COMPATIBILITY.md:69`) plus `max_parallel == 1` assertion in `export_harnesses.py --self-test`.
- **M6 (PROPOSE FIX → applied):** Updated `d_ok8:1771-1772` and `d_3b:1806-1807` citations.
- **N1 (PROPOSE FIX → applied):** Updated all drifted line-range citations in `docs/designs/s021-pack-bugfixes.md`.
- **N2 (PROPOSE FIX → applied):** Added `--check` exit `1` detection note for `sdlc-1-1` and deduplicated repeated fresh-session text in `sdlc-3b:11`.
- **N3 (PROPOSE FIX → applied):** Corrected `$ARGUMENTS only` wording to `no $0/$1` per `validate_skills.py:430`.
- **N4 (PROPOSE FIX → applied):** Added missing-slash normalization on `cmd_next()` line 1190 fallback.
- **N5 (PROPOSE FIX → applied):** Kept `sdlc-3b-3` byte (`<= 2560`) and description (`<= 100`) caps explicit.
- **Intra-wave note (applied):** Clarified that `Fresh session: yes` on `3b-2..3b-4` / `7-2..7-3` means staying in the same fresh review session.
