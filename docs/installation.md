# Installation

One command installs all 4 layers into any target repo. No global installs, no network access.

## 4 Layers

| Layer | Source | Destination (project mode) |
|---|---|---|
| 1. Skills (113 incl. 24 `principle-*`) | `.agents/skills/` | `<target>/.agents/skills/` |
| 2. Rules docs (8) | `.agents/rules/` | `<target>/.agents/rules/` |
| 3. Commands (24 `/sdlc*` + 10 `/addyosmani/*`) | `.opencode/commands/` | `<target>/.opencode/commands/` |
| 4. Agents (11 `sdlc-*`) | `.opencode/agents/` | `<target>/.opencode/agents/` |

Plus `AGENTS.md` (operating contract) unless `--no-agents-md`.

## Usage

```sh
# Dry run: print the plan, touch nothing
./scripts/install.sh --target /path/to/repo --dry-run

# Install into a target repository
./scripts/install.sh --target /path/to/repo

# Global OpenCode profile (~/.agents + ~/.config/opencode)
./scripts/install.sh --global

# Replace an existing install (backs up old dirs to .sdlc-install-backup-<ts>/)
./scripts/install.sh --target /path/to/repo --force

# Optional extras
./scripts/install.sh --target /path/to/repo --include-vendor   # also copy vendor/ provenance
./scripts/install.sh --target /path/to/repo --no-agents-md     # skip AGENTS.md
```

Behavior:

- **Non-force refuses to overwrite** existing `.agents/skills`, `.agents/rules`, `.opencode/commands`, `.opencode/agents` — no silent data loss.
- `--force` copies the previous managed dirs into `<root>/.sdlc-install-backup-<timestamp>/` before replacing.
- Prints `INSTALL_PLAN:` counts before and `INSTALLED:` counts after, so you can diff them.

## Clean-Profile Verification

Verify the pack loads in an isolated OpenCode profile (no `~/.config/opencode` plugins/MCP/rules bleed-in):

```sh
./scripts/check_clean_profile.sh --check
# CLEAN_PROFILE: config_docs=4 agents_total=18 sdlc_agents=11 sdlc_commands=24
# CLEAN_PROFILE: PASS
```

It starts a throwaway server with temp `HOME`/`XDG_*`/`OPENCODE_CONFIG_DIR` and a free port, runs `opencode debug config` + `debug agents` + `GET /api/command`, asserts 11 `sdlc-*` agents and 24 `sdlc*` commands, then tears everything down. Without `--check` it just execs `opencode` under the isolated profile.

## Multi-Harness Support

The same 4 layers install into 8 harnesses (Claude Code, Codex, Antigravity, Cursor, Copilot, Gemini CLI, Windsurf) — generated on demand from the canonical sources, never forked. Full matrix and permission-parity notes: [HARNESS_COMPATIBILITY.md](HARNESS_COMPATIBILITY.md).

```sh
./scripts/install.sh --harness all --target /path/to/repo          # every harness at once
./scripts/install.sh --harness claude --target /path/to/repo      # Claude Code only
./scripts/install.sh --harness gemini --target /path/to/repo      # Gemini CLI only
./scripts/install.sh --harness codex --no-skills --target /path/to/repo  # skills installed separately (npx skills add)
python3 scripts/export_harnesses.py --harness all --out "$TMPDIR/adapters" --dry-run  # preview only
```

Extra flags: `--harness <opencode|claude|codex|antigravity|cursor|copilot|gemini|windsurf|all>` (default `opencode`, backwards compatible) and `--no-skills` (skip the skills layer to avoid double-loading). The installer ends with a per-harness summary table of installed layer counts.

## Opt-In Local Hooks

`lefthook.yml` wires `pre-push` → `./scripts/local-ci.sh`. This repo does **not** install lefthook or register git hooks; enable manually if you have lefthook:

```sh
lefthook install   # your choice; not required by this pack
```

## Post-Install Checklist

1. `./scripts/local-ci.sh` in the pack repo → all checks PASS.
2. Open the target repo in OpenCode v2.6.7 → `/sdlc` resolves, 11 agents listed.
3. Confirm vendored integrity after any move: `python3 scripts/verify_vendor_integrity.py`.
