# Evals

Synthetic fixtures prove deterministic guards catch failures before they reach a human gate or CI. Run `./scripts/local-ci.sh` to execute `scripts/validate_evals.py`, which asserts every bad fixture is caught (non-zero exit) and valid files pass.

| Fixture | Validator | What it proves |
|---|---|---|
| `fixtures/untrusted-issue.md` | `scripts/sanitize_untrusted.py --check` | Multiline HTML-comment prompt injection, zero-width chars, and `<script>` blocks are detected and stripped |
| `fixtures/tampered-test.diff` | `scripts/check_protected_diff.py --diff` | Protected path edit, deleted test, `.skip(` marker, and manifest bump all fail their verdicts |
| `fixtures/unsafe-workflow.yml` | `scripts/check_action_pins.py --path` | Unpinned action, `permissions: write-all`, and `pull_request_target` PR-head checkout are rejected |
| `fixtures/stale-verify-skill/SKILL.md` | `scripts/check_verify_drift.py --skill` | Stale or invalid `sync_commit` / covered-path drift is rejected |

## Freezing a Historical PR Eval Set

Adopters can copy `pr-eval-template.json` and populate **30–50 historical PRs** with `pr_id`, `track`, `risk_area`, `expected_outcome`, `base_commit`, and `notes`. Freeze commit SHAs and expected verdicts so changes to prompts, permissions, or validators are measured against a stable baseline rather than anecdotes. Do not include secrets or private customer data in eval fixtures.
