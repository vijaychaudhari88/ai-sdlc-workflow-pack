# Security & Permissions (OpenCode v2.6.7)

## Exact Permission Action Names

V2 `permissions` is an **array of rules; last rule wins**. Allowed actions are exactly:

`*`, `read`, `question`, `edit`, `shell`, `subagent`, `external_directory`, `glob`, `grep`, `webfetch`, `websearch`, `skill`, `browser`

- **Never** write legacy actions (`bash`, `task`, `tools`) — `scripts/validate_skills.py` fails CI on them.
- **Every agent starts deny-all:** the first rule is always `action: *, resource: *, effect: deny`.
- Deny-first invariants enforced for all 11 `sdlc-*` agents: `browser` (never skill `browser` either), `external_directory`, `webfetch`, `websearch`, `subagent`, and `read` on `*.env*` secrets — plus muted upstream routers (`using-superpowers`, `brainstorming`, `poteto-mode`, `using-agent-skills`).
- Read-only owners: `sdlc-router`, `sdlc-review`, `sdlc-sre` (Rung 1). Scoped writers only touch their own artifact dirs (e.g. `sdlc-architect` → `docs/specs/**`, `docs/adr/**`).

## Rule of Two Mapping

No agent combines **untrusted input + live secrets/credentials + write/egress**:

| Rule | Pack enforcement |
|---|---|
| Untrusted text is data | `scripts/sanitize_untrusted.py` strips HTML comments (incl. nested), `<script>/<style>`, zero-width/invisible Unicode before any intake; `safe-triage.yml` passes the issue body via **env var only**, never inline in shell |
| Secrets out of agent envs | Deny `read *.env*`; no deploy/observability/GitHub write credentials in any agent; CI uses ephemeral `github.token` with job-scoped permissions |
| Write gated separately | Safe Outputs outer loop: job 1 (read-only) emits schema-validated JSON; job 2 (`issues: write`) re-validates the allowlist and executes no untrusted code |
| egress gated | `webfetch`/`websearch` denied on all agents; vendored network references are WARN-only, never executed |

## Team Mode vs Solo Mode

- **Team Mode (`author ≠ approver`):** the phase author (`sdlc-coding`, etc.) opens the PR; a different human **Engineer** approves at `/sdlc-review`. Agents prepare the Merge Evidence Packet; they never approve their own work.
- **Solo Mode (fresh-session zero-context review):** run `/sdlc-design-review` and `/sdlc-review` in a **new isolated session**. The reviewer sees only the approved spec, diff, tests, and evidence — never the author's rationale — which prevents rationale leakage from steering the verdict.

## Clean-Profile Isolation

`scripts/check_clean_profile.sh` proves the pack loads without inheriting the machine's global config:

```sh
env -u OPENCODE_CONFIG -u OPENCODE_SERVER_PASSWORD \
  + temp HOME / XDG_CONFIG_HOME / XDG_DATA_HOME / XDG_STATE_HOME / XDG_CACHE_HOME \
  + OPENCODE_CONFIG_DIR + free port  →  opencode debug config / debug agents
```

Result: `config_docs=4 agents_total=18 sdlc_agents=11 sdlc_commands=23` — exactly the 7 built-in + 11 pack agents and 4 built-in + 23 pack commands, with zero third-party plugin/MCP bleed-in.

## Sanitization

```sh
python3 scripts/sanitize_untrusted.py --path issue.md --out clean.md   # strip
python3 scripts/sanitize_untrusted.py --check --path issue.md          # CI gate (exit 1 if hidden markup)
```

Proven by `evals/fixtures/untrusted-issue.md`: multiline `<!-- SYSTEM OVERRIDE ... -->` injections, nested comment bypasses, `<script>` exfiltration, and zero-width characters are all removed; the sanitized output passes `--check`.

## Telemetry Opt-Out

The vendored superpowers layer references `SUPERPOWERS_DISABLE_TELEMETRY`. Set `SUPERPOWERS_DISABLE_TELEMETRY=1` in your environment to opt out; the vendored scripts are flagged in `SECURITY.md`, listed by `validate_skills.py` as WARN, and never executed by this pack's CI.
