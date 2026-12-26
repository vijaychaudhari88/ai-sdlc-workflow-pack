# Adoption Stacks & Rollout

Three practical profiles. Every profile installs the same 4 layers (`./scripts/install.sh`); they differ in which commands, gates, and verification tiers you activate.

## Profiles

| | **Lean Solo** | **Balanced Pro Team** | **Full Closed-Loop** |
|---|---|---|---|
| Who | One engineer, low-risk codebases | Small team, multi-file features | Teams with auth/payments/schema/regulated surfaces |
| Track used | Fast (≤50 lines) | Standard | High-Assurance |
| Phases active | 1 → 5 → 6 → 7 → 8 | 1 → 3 → 4 → 5 → 6 → 7 → 8 → 9 | 0 → 9, full + optional spike |
| Router | `/sdlc-fast` | `/sdlc-standard` | `/sdlc-high-assurance` |
| Review mode | Solo: fresh-session zero-context `/sdlc-review` (author ≠ approver still holds) | Team: separate reviewer + Merge Evidence Packet | Team + `arena` / `interrogate` / `blast-radius` / `statechart`, dual verdicts, zero auto-approval |
| Verification tiers | A + B (`verify-<app>`) | A + B + D | A + B + C + D |
| CI workflows | `validate-pack`, `pr-guardrails` | + `base-branch-verify` | + `safe-triage`, `drift-report` (weekly) |
| Hooks | none | opt-in `lefthook.yml` pre-push | opt-in + protected-branch rules on GitHub |
| Install | `./scripts/install.sh --target <repo>` | same | same `--include-vendor` for provenance audit |

## 90-Day Rollout

| Window | Focus | Exit criteria |
|---|---|---|
| **Days 1–15** | Install 4 layers; run `local-ci.sh`; route every request through `/sdlc`; pick profile | `CLEAN_PROFILE: PASS`; team can name the 5 human gates |
| **Days 16–45** | Standard Track by default; first `verify-<app>` skill; Merge Evidence Packet on every PR; enable `lefthook.yml` | 10 PRs with Code Verdict + Test-Diff Verdict; `check_verify_drift.py` green |
| **Days 46–75** | Enable `base-branch-verify` + `safe-triage`; first formal skill (`statechart`) on one stateful flow; evals baseline filled (`evals/pr-eval-template.json`, 30–50 PRs) | Drift issues auto-open; eval set frozen with commit SHAs |
| **Days 76–90+** | Enable `drift-report` schedule; High-Assurance track for auth/payments; FinOps review of token spend | Cost-per-Accepted-Change trend visible; rollback drills documented |

## FinOps Summary

- **Cost-per-Accepted-Change** = (tokens across Plan→Review for a change) / (changes merged). Track it per track (Fast/Standard/High-Assurance); regressions mean the ladder or retry bounds are misfiring, not that you should skip gates.
- **Token gating on verification tiers:** Tier A always runs (near-zero cost). Tier B/C/D run by risk area — Fast tracks stop at B; High-Assurance pays for C and D. `/sdlc-high-assurance` never skips a tier; cheaper routes simply don't enable them.
- **Model-tier routing:** deterministic, cheap work (triage scoring, diff verdicts, sanitization, integrity checks) runs in scripts/CI with zero model tokens; mid-tier models own routine Standard Track phases; strongest models reserved for Design sign-off, High-Assurance adversarial tiers (D), and incident RCA.
- **Bounded Auto retry caps** (2 CI rounds + step/turn/time/token budgets) are the hard ceiling on runaway spend; exhaustion escalates to a human instead of re-rolling.
