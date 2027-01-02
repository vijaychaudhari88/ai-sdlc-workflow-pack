# Harness Compatibility — `universal`, `dsh`, + 8 AI Coding Tools

The pack's canonical sources are `.opencode/agents/sdlc-*.md`, `.opencode/commands/sdlc*.md`, `.agents/skills/`, `.agents/rules/`, and `AGENTS.md`. Nothing else is hand-maintained: `scripts/export_harnesses.py` generates per-harness adapter trees on demand, and `scripts/install.sh --harness <list|all>` installs them into a target repo (`--preset full --harness universal` is the default). **Never fork or hand-edit copies of the 113 skills.**

For Tier 2 control planes (T3 Code, Orca, Pi CLI / Pi Roam, `dsh`, AntiGem) and branch-scoped `scripts/handoff.py` batons, see [CONTROL_PLANES.md](CONTROL_PLANES.md).

## Support Matrix

| Harness | Skills Path | Commands/Prompts Path | Rules/Context Path | Agents Path | Install Command | One-Method-Only Warning |
|---|---|---|---|---|---|---|
| **universal** (Tier 0 default) | `.agents/skills/` *(incl. `sdlc-auto-route`)* | — *(uses `AGENTS.md`)* | `.agents/rules/` + `AGENTS.md` | — | `./scripts/install.sh --target <repo>` | Cleanest core; zero tool-specific dot-dir clutter |
| **dsh** (DeepSeek Harness) | `.agents/skills/` *(rank 200; incl. `sdlc-auto-route`)* | — *(uses `AGENTS.md`)* | `.agents/rules/` + `AGENTS.md` | — | `./scripts/install.sh --harness dsh --target <repo>` | No deprecated `.dsh-plugin` manifest; strict YAML booleans checked by `validate_skills.py` |
| **opencode** (native) | `.agents/skills/` | `.opencode/commands/sdlc*.md` + `addyosmani/` | `.agents/rules/` + `AGENTS.md` | `.opencode/agents/sdlc-*.md` | `./scripts/install.sh --harness opencode --target <repo>` | None — canonical layout |
| **claude** (Claude Code) | `.claude/skills/` *(or POSIX symlink via `--link-skills`)* | `.claude/commands/sdlc*.md` + `addyosmani/` | `CLAUDE.md` → `@AGENTS.md` *(skip with `--claude-md off` on `2.1.277+`)* | `.claude/agents/sdlc-*.md` | `./scripts/install.sh --harness claude --target <repo>` | Don't load skills twice if you also run `npx skills add` |
| **codex** (OpenAI Codex CLI) | `.agents/skills/` | `.codex/prompts/sdlc*.md` | `AGENTS.md` (native) | — (Codex has no subagents) | `./scripts/install.sh --harness codex --target <repo>` | `--no-skills` if skills installed separately |
| **antigravity** (Google `agy`) | `.agents/skills/` (`63` router+alias in `full` / `4` in `slim` / `60` in `slim --aliases-in-slim`) | legacy opt-in `.agents/workflows/` (`--antigravity-legacy-workflows`) | `.agents/rules/` + `AGENTS.md` | `.agents/agents/` (`17`, opt-out `--no-antigravity-agents`; reuses `vendor/agents/egm/*.md`) | `./scripts/install.sh --harness antigravity --skill-tier standard --target <repo>` | `disable-slash-command: true` defaults **ON** only for solo `antigravity` (hides `/` menu clutter only, NOT preload budget; OFF on multi-harness unless `--antigravity-hide-vendored-slash`) |
| **cursor** (Cursor / Grok Build) | `.cursor/skills/` (`63` router+alias) | legacy opt-in `.cursor/commands/` (`--include-legacy-commands`) | `.cursor/rules/sdlc-router.mdc` + `.mdc` rules + `AGENTS.md` | — | `./scripts/install.sh --harness cursor --target <repo>` | Enable Cursor's `enableSkills` setting |
| **copilot** (GitHub Copilot) | `.github/skills/` (`63` router+alias) | `.github/prompts/*.prompt.md` (`mode: agent`, `63`) | `.github/copilot-instructions.md` + `AGENTS.md` | — | `./scripts/install.sh --harness copilot --target <repo>` | Prompt files need Copilot agent mode |
| **gemini** (Gemini CLI) | `.agents/skills/` (`63` router+alias) | `.gemini/commands/*.toml` (`63`) | `GEMINI.md` → `@AGENTS.md` | — | `./scripts/install.sh --harness gemini --target <repo>` | TOML `{{args}}` not `$ARGUMENTS` (handled by exporter) |
| **windsurf** (Windsurf / Devin Desktop; alias `--harness devin`) | `.agents/skills/` (`63` router+alias, invoke `@sdlc-*`) | legacy opt-in `.windsurf/workflows/` (`--include-legacy-commands`, `<=12,000` chars) | `.windsurf/rules/sdlc-router.md` + `egm.md` + `AGENTS.md` | — | `./scripts/install.sh --harness devin --target <repo>` | `--harness devin` canonicalizes to `"windsurf"` in `.sdlc-install.json` v2 |

### Antigravity Budget, Indexing & `agentScript` Notes
- **20,000-token budget vs `/` menu clutter:** `disable-slash-command: true` reduces `/` menu clutter only — it does **not** remove skill descriptions from model preload context. Use `--skill-tier core` or `standard` to stay inside Antigravity's customization budget.
- **Shared `.agents/skills/` safety:** In multi-harness installs (e.g., `--harness antigravity,opencode` or `antigravity,codex`), `disable-slash-command: true` defaults **OFF** so co-installed harnesses are not mutated silently.
- **First-open indexing & quotas:** Run `/skills reload` after installing; open an active workspace document if skills do not index on first open. Check `/usage` when invoking `.agents/agents/*` (`subagent: true`, `mainAgent: false`) for `agentScript` quota behavior.

### Additional Data-Driven Targets (`data/harnesses.json`, `"confidence": "best-effort"`)
On-demand only (excluded from `--harness all`; share generic emitters with zero custom code forks): `cline` (`skills_dir: .agents/skills` marked best-effort), `roo`, `kilo`, `kiro`, `pi`, `omp`, `continue`, `amazonq`, `augment`, `factory`, `junie`, `qwen`, `crush`, `codebuddy`, `qoder`, `lingma`, `costrict`, `iflow`, `ibmbob`, `commandcode`, `sourcecraft`, plus skills-only targets (`hermes`, `kimi`, `vibe`, `rovodev`, `forge`, `minimax`, `codearts`).

Install all 8 CLI adapters at once: `./scripts/install.sh --harness all --target <repo>` (or a comma list like `--harness opencode,claude,antigravity,dsh`). Export without installing: `python3 scripts/export_harnesses.py --harness all --out <dir> [--include-skills] [--claude-md off] [--dry-run]`.

**One method only:** pick either the installer **or** `npx skills add` / `orca skills` for the skills layer — never both in the same target, or every skill loads twice and doubles context cost. Foreign directories inside `.agents/skills/` are preserved during `--upgrade` (`.sdlc-install.json` v2 tracks `managed_hashes` and `file_owners`).

## Permission Parity

OpenCode V2 enforces least-privilege `permissions` arrays **natively** in `.opencode/agents/sdlc-*.md` (deny-first `*`, scoped `edit`/`shell`/`skill` allows). On the other 7 harnesses, role boundaries are **prompt-only and advisory** — Claude/Codex/Cursor/Copilot/Gemini will read the `Role & Boundaries` note but cannot enforce it. Pair every non-OpenCode install with hard gates:

- `scripts/check_protected_diff.py` — blocks edits to `.github/`, `.opencode/`, `.agents/`, `vendor/`, `AGENTS.md`, `opencode.jsonc`, manifests.
- `CODEOWNERS` — human review required on protected paths.
- CI gates (`validate-pack.yml`, `drift-report.yml`) — vendored-integrity SHA-256 check, command/agent count asserts, `TEST_DIFF_VERDICT`.

Rule of Two still applies on every harness: never combine untrusted input + live secrets + write/egress in one turn.

## Zero-Context Isolation

Two commands **must** run in a fresh isolated session (zero shared context with the author): `/sdlc-design-review` and `/sdlc-review`. Per harness:

- **opencode / claude / codex:** open a new session/window, paste the command.
- **cursor / copilot:** new chat with the prompt file; clear context first.
- **gemini / windsurf / antigravity:** new conversation — no prior turns carried in.

The reviewer must see only the approved spec, diff, tests, and evidence — never the author's rationale.

## Subagents & Wave Batching (Max 2 Parallel)

`sdlc-architect`, `sdlc-coding`, `sdlc-review`, `sdlc-qa` allow selective fresh-context subagents; the other 7 phase agents deny them. Six read-only `egm-*` wrappers reference verbatim `vendor/agents/egm/*.md` personas (no duplicated content). Never spawn **more than 2 subagents in parallel** — batch larger fan-outs into sequential waves of 2 to avoid free API rate limits.

| Harness | Fresh-context delegation | Max-2 enforcement |
|---|---|---|
| opencode | native `.opencode/agents/egm-*.md` + bounded phase workers | V2 `subagent` allowlist + agent body rule |
| claude | `.claude/agents/` (17 agents, incl. 6 `egm-*`) | `CLAUDE.md` + `Role & Boundaries` |
| codex | fresh-session wave-batched prompts | `AGENTS.md` Subagent Policy |
| antigravity | fresh-session wave-batched workflows | `AGENTS.md` Subagent Policy |
| cursor | new chat per wave slot | `.cursor/rules/sdlc-router.mdc` |
| copilot | new agent-mode chat per wave slot | `.github/copilot-instructions.md` |
| gemini | new conversation per wave slot | `GEMINI.md` |
| windsurf | new conversation per wave slot | `.windsurf/rules/sdlc-router.md` |

EGM Goldfish sequence (`2 + 2 + 1 + 1`): Wave 1 `egm-design` + `egm-zoom-out` → Wave 2 `egm-codebase-details` + `egm-comprehension` → Wave 3a `egm-inventive-catalyst` → Wave 3b `egm-synthesizer` (final dedupe/report).

## Repo Bloat

`adapters/` is **not committed**: the exporter regenerates host layouts on demand at install time, so the 113 skills are never duplicated in git. Test exports belong in `$TMPDIR`, not the repo.

### Known Upstream Relative Refs (Read-Only Vendored Originals)
Vendored skills under `.agents/skills/` stay byte-for-byte intact and are not edited. A few upstream docs link to plugin-root files that do not ship inside consumer repos:
- `egm-bootstrap` / `egm-draft`: `.agents/resources/execution_instructions.md`, `.agents/resources/formats/resolver.md`, `.agents/docs/codex.md`, `.agents/docs/harnesses.md` — ignore and use local `AGENTS.md`, `templates/SPEC.md`, and this guide.
- `no-prose`: `../poteto-mode/playbooks/eval.md` — skip (`poteto-mode` is intentionally denied in default phase agents).

## See Also

- [CONTROL_PLANES.md](CONTROL_PLANES.md) — Tier 2 control planes (T3 Code, Orca, Pi Roam, `dsh`, AntiGem) & `scripts/handoff.py`
- [installation.md](installation.md) — installer flags and per-harness examples
- [USER_GUIDE.md](USER_GUIDE.md) — which harness fits your team
- [../AGENTS.md](../AGENTS.md) — operating contract (read by every harness via pointer files)
