# Spec: Step 021 Pack Bugfixes (`s021-pack-bugfixes`)

Status: Approved (post-3b `egm-resolve`) | Branch target: `fix/s021-pack-bugs` (from `main` @ `d7994fb`)
Scope: 4 fixes in `ai-sdlc-workflow-pack`. Out of scope: `dairy-sathi`, vendored originals, `VENDOR_MANIFEST.json`, `DISTILL_MANIFEST.json`.

## 1. Root Causes (`how` / `why`)

1. **`scripts/handoff.py:719-754, 999-1010` — Legacy `--next /sdlc-*` leaves `active_phase` / `<p>▶` stuck**
   - `_normalize_phase_token()` only checks `TRACKED_PHASES` and `ALIAS_PROGRESSION`, ignoring `COMMAND_TO_PHASE` (`handoff.py:1029-1055`, which holds only 18 phase commands + aliases; router/help commands are absent).
   - Calling `release --complete 3 --next /sdlc-design-review` yields `next_base=None`, bypassing the ISS-005 `active_phase` advance (`handoff.py:746-754`). It also drops `next_base` in `next_stays_in_review` and `review_completed` (`handoff.py:726-734`).
   - Same gap when `--next` omits leading `/` for a legacy command (`handoff.py:719-723`).

2. **`scripts/handoff.py:1190-1203` — `Fresh session: yes` missed when `next_command` targets review from an earlier phase**
   - `cmd_next()` checks only `baton.fresh_review_required` and `meta_fresh` of `active_phase`. When `active_phase` is `3` or `6` and `next_command` targets `/sdlc-design-review`, `3b*`, `/sdlc-review`, `/sdlc-blast-radius`, or `7*` without `fresh_review_required=True`, it prints `Fresh session: no`.
   - Note (intra-wave semantics): For `3b-2..3b-4` and `7-2..7-3`, `Fresh session: yes` means staying in the **same** fresh review session (so Wave 1–3a findings reach Wave 3b `egm-synthesizer`), not opening a brand-new context per sub-step.
   - `handoff.py --self-test` audit: **0** existing tests assert `Fresh session: no` on intra-phase `3b-2..3b-4` or `7-2..7-3` (tests 10a/10c assert `fresh_session is True`). Existing `False` assertions (`d_ok8:1771-1772`, `d_3b:1806-1807`) are post-`--complete` exits to phases `8` and `4`.

3. **`aliases/sdlc-3b-3/ALIAS.md:3,11` & `aliases/manifest.json:434-452` — Wave 3 race between catalyst and synthesizer**
   - Current wording spawns `egm-inventive-catalyst + egm-synthesizer` in parallel (`max_parallel: 2`). `egm-synthesizer` must deduplicate Wave 1–2 **and** `egm-inventive-catalyst` findings, so parallel execution drops catalyst output.
   - `scripts/validate_skills.py:387-455` has **no** schema restriction on `max_parallel` or `subagent_wave`; setting `max_parallel: 1` is valid.
   - Stale live pack docs: `docs/AGENT_GUIDE.md:98` (also remove `"wait for both in a wave before launching the next"`), `docs/HARNESS_COMPATIBILITY.md:69` (also replace `"(2 + 2 + 2)"`), and `README.md:304`. Historical design/review docs remain untouched.

4. **`aliases/sdlc-3b/ALIAS.md:11-12` & `aliases/sdlc-1-1/ALIAS.md:11-12` — Unqualified script & missing `--path`**
   - `sdlc-3b` instructs running `scripts/check_clean_profile.sh` without noting it exists only in the pack repo (and duplicates the fresh-session phrase on line 11).
   - `sdlc-1-1` instructs running `scripts/sanitize_untrusted.py` without documenting `--path <file>` (`scripts/sanitize_untrusted.py:36-41` defaults to stdin; positional args exit `2`; `--check` exits `1` when hidden markup is found, which is expected detection).

## 2. Minimal Edits

- **`scripts/handoff.py`**
  - In `_normalize_phase_token()`: after `TRACKED_PHASES` and `ALIAS_PROGRESSION`, check `COMMAND_TO_PHASE.get(f"/{tok}")` and return `(ph, None)` (`alias_id=None` preserves `_alias_footer_hint` and intra-phase alias guards).
  - In `cmd_release()`:
    - Normalize missing leading `/` when `f"/{nt_tok}" in COMMAND_TO_PHASE`.
    - Preserve `314b66c`'s `review_completed` and `next_stays_in_review and next_alias is not None` guards (note: with Fix 1, `--complete 3b --next /sdlc-design-review` now sets `next_base="3b"`, intentionally keeping `review_completed=False` while staying on review).
    - **Decision 1:** When `final_active_phase in ("3b", "7")`, persist `fresh_review_required = True` (overriding line 741's clear when advancing from `--phase 3`/`6` into review via `--next /sdlc-design-review` or `/sdlc-review`). Valid exits (`--complete 3b --design-review ... --next /sdlc-4-1` and `--complete 7 --merge-evidence ... --next /sdlc-8-1`) still clear `fresh_review_required` to `False`.
  - Add `FRESH_REVIEW_TARGETS` = all `3b`/`7` alias IDs from `ALIAS_PROGRESSION` **plus** `{"sdlc-design-review", "sdlc-review", "sdlc-blast-radius"}` (**Decision 2:** aligns `/sdlc-blast-radius` with `sdlc-7b`). Add `_is_fresh_review_command(cmd)` checking normalized first token (with or without `/`).
  - In `cmd_next()`: OR `next_needs_fresh` into `fresh_session` (explicit precedence: if `next_command` targets a review command, `fresh_session=True` even if `review_already_done` would have been `True`). Also normalize missing leading `/` on line 1190's `COMMAND_TO_PHASE.get(...)` fallback.
  - Add `--self-test` regressions: (a) legacy `release --phase 3 --complete 3 --next /sdlc-design-review` advances `active_phase` to `3b`, persists `fresh_review_required=True`, and renders `3✓ 3b▶` + `Fresh session: yes`; (b) legacy `release --phase 6 --complete 6 --next sdlc-review` (without leading `/`, with TDD/QA receipt or skip reason) advances to `7` with `fresh_review_required=True` + `Fresh session: yes`, and `cmd_next()` prints `Fresh session: yes` for legacy/numbered `3b*`, `7*`, `/sdlc-blast-radius`, and `sdlc-7b` (with/without `/`); (c) exiting `3b` or legacy `/sdlc-design-review` / `/sdlc-review` without `--complete` keeps `fresh_review_required=True`; (d) completing `3b → /sdlc-4-1` and `7 → /sdlc-8-1` still yields `Fresh session: no`.
- **`aliases/sdlc-3b-3/ALIAS.md`** (allowed frontmatter keys only: `name`, `description`, `compatibility`, `metadata`, `allowed-tools`; `<= 2560` bytes; `description <= 100` chars; no `$0`/`$1`; zero `!` shell blocks)
  - Update description & step 2 to sequential **Wave 3a (`egm-inventive-catalyst`) → Wave 3b (`egm-synthesizer`)**, explicitly requiring Wave 3a + Waves 1–2 findings before Wave 3b runs.
- **`aliases/manifest.json`**
  - Set `sdlc-3b-3.max_parallel` from `2` to `1` (`ALIAS_PROGRESSION` only stores `(phase, next_full, next_fast)`, so parity is unaffected).
- **Live pack docs (sync Wave 3 wording):** `docs/AGENT_GUIDE.md:98`, `docs/HARNESS_COMPATIBILITY.md:69`, `README.md:304`.
- **`aliases/sdlc-3b/ALIAS.md`**
  - Qualify `scripts/check_clean_profile.sh` with `(pack repo only, if present)` in steps 2 and 3; deduplicate the repeated fresh-session sentence in step 2.
- **`aliases/sdlc-1-1/ALIAS.md`**
  - Document exact invocation: ``python3 scripts/sanitize_untrusted.py --path <file> --check`` / ``--out <file>`` (noting `--check` exits `1` when hidden markup is detected).

## 3. `pstack: correct` Regression Encoding

- `scripts/handoff.py --self-test`: deterministic assertions for Fix 1 (legacy `--next /sdlc-*` advancement + `✓` + `fresh_review_required` persistence + `314b66c` guards) and Fix 2 (`Fresh session: yes` for legacy + numbered `3b*`/`7*`/`/sdlc-blast-radius`, with/without `/`).
- `scripts/export_harnesses.py --self-test`: assert `aliases/manifest.json` `sdlc-3b-3.max_parallel == 1`, plus compiled `sdlc-3b-3`, `sdlc-3b`, and `sdlc-1-1` outputs carry sequential Wave 3a→3b wording, `(pack repo only, if present)`, and `--path <file>`.

## 4. `pstack: blast-radius` & Verification

- Compiled outputs affected: `sdlc-3b-3`, `sdlc-3b`, `sdlc-1-1` across OpenCode (`.opencode/commands/`), Antigravity (`.agents/skills/`), Gemini (`.gemini/commands/*.toml`), and other harness exports.
- Verification suite: `handoff.py --self-test`, `export_harnesses.py --self-test`, `validate_skills.py` (`errors=0`, `desc_gt_500=2`), `verify_vendor_integrity.py` (`checked=196 entries=178 errors=0`), `check_clean_profile.sh --check` (`11/6/25/56`), `local-ci.sh`, line-cap check (`AGENTS.md <= 145`, `sdlc-auto-route < 120`), zero `!` shell blocks regex on modified aliases, and `$TMPDIR/s021-pack-export` `--harness all` proof (cleaned up afterward).
