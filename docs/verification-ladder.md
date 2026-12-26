# Verification Ladder — "Prove It Works"

Four tiers, each strictly stronger. Never claim completion at a higher tier than you executed; evidence before assertions (`verification-before-completion`, `no-prose`).

| Tier | Question | Skills / commands | Cost |
|---|---|---|---|
| **A. Smoke** | Does it run at all? | Run the command/test; exit 0 | Minimal |
| **B. Behavior** | Does it do the right thing on real paths? | `verify-<app>` project skill, created by `create-verification-skill`, refreshed by `maintain-verification-skill` → `/sdlc-verify-create`, `/sdlc-verify-maintain` | Token-gated (Tier B) |
| **C. Formal** | Can the contract be stated and checked exhaustively? | `create-formal-verification-skill`, `maintain-formal-verification-skill`, `statechart` → `/sdlc-formal-create`, `/sdlc-formal-maintain` | Token-gated (Tier C) |
| **D. Adversarial** | Who says it breaks? | `blast-radius`, `interrogate`, `show-me-your-work`, `benchmark-checklist`, `correct` | Token-gated (Tier D) |

## Tier B — Project Verification Skills

`create-verification-skill` scaffolds a `verify-<app>` skill in the **project** (`.agents/skills/verify-<app>/SKILL.md`) encoding: commands to run, fixtures, expected outputs, and drift metadata:

```yaml
sync_commit: <40-char sha>          # commit where skill last matched the code
covered_paths: ["src/", "tests/"]   # paths the skill proves
```

- **Drift gate:** `python3 scripts/check_verify_drift.py` runs `git diff <sync_commit>..HEAD -- <covered_paths>` and **fails** when covered code changed without the skill being re-synced. Zero project `verify-*` skills → PASS (0 skills), by design.
- `maintain-verification-skill` updates `sync_commit` only after re-running the proof — never as a paper edit.

## Tier C — Formal Contracts

For stateful or safety-relevant behavior: `create-formal-verification-skill` records the invariant as an executable contract; `statechart` models states/transitions so unreachable states and missing guards are provable, not assumed. Refresh via `/sdlc-formal-maintain` when the state machine changes.

## Tier D — Adversarial Proof

Run before the Review gate on High-Assurance tracks:

- `blast-radius` — what else breaks if this change is wrong?
- `interrogate` — challenge every assumption in the diff with evidence.
- `show-me-your-work` — link commands run + outputs; no prose-only claims.
- `benchmark-checklist` — perf claims need numbers, not adjectives.
- `correct` — fix found weaknesses; re-run the ladder from Tier A.

## Scratch-Break Self-Proof

Before declaring done, break out of the edit loop: in a **scratch context** (temp dir / clean profile / fresh session) re-run the verification commands from zero and paste their output into the evidence packet. The pack's own instantiation: `./scripts/local-ci.sh` + `./scripts/check_clean_profile.sh --check` are the scratch-break proof for this repository — deterministic, secret-free, and identical locally and in `validate-pack.yml`.

## Bounded Auto Retry (Build ↔ Test)

At most **2 CI repair rounds** by default plus hard step/turn/time/token caps. On exhaustion: stop, write evidence, escalate to the human gate. Never weaken tests to pass — `scripts/check_protected_diff.py` emits `TEST_DIFF_VERDICT` and hard-fails on deleted tests, `.skip(` markers, and assertion bypasses.
