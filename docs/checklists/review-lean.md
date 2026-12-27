# Lean Review, Scale & Debt Checklist (Lazy-Loaded)

Load during **Phase 7 (`sdlc-review`)** when auditing diffs for bugs, load limits, bloat, or code-level deferrals. Report only; never edit code or weaken gates.

## 1. Concrete-Case, Caller & Boundary Checks

- **Concrete case:** Require a specific failing input or scenario before reporting a bug or blocker. No concrete case, no finding.
- **Caller grep:** Grep every caller (including tests, config, and string refs) before deleting code or changing interfaces.
- **Boundary ±1:** Test values just below and just above every changed limit against the code's own rule, not only ticket examples.
- **Expected-load scale:** Judge against stated load (single-user CLI vs. concurrent service); flag check-then-write races, unbounded growth, N+1 loops, and per-process mutable state.

## 2. Lean Cut Tags & Never-Cut Guardrails

- **Cut tags:** Label every lean suggestion with `delete`, `reuse <path>`, `stdlib`, `yagni`, `merge`, or `split-by-job` (never split by line count). Optional summary: `Lean: -<N> lines possible.`
- **Never cut:** Correctness invariants, auth/tenant checks, boundary/input validation, explicit error handling preventing data loss, accessibility, or tests.
- **Named limits:** Skip code carrying a `shortcut:` or `DEFERRED:` comment whose stated limit has not been crossed.
- **Finding format:** For non-obvious findings, use four concise parts: **What this is** / **Problem** / **Fix** / **If we skip it**.

## 3. In-Code `shortcut:` / `DEFERRED:` Debt Scan

- Run read-only: `git grep --no-index --exclude-standard -nE '(#|//|/\*) ?(shortcut|DEFERRED):'`
- Report each match as: `<file>:<line>, <simplified>. ceiling: <limit>. upgrade: <trigger>.`
- Flag any entry missing an upgrade path or revisit trigger as **`no-trigger`**.
- If no matches exist, note `No shortcut debt.`
