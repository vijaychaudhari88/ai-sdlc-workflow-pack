# Installation

One command installs all 4 layers into any target repo. No global installs, no network access.

## 4 Layers

| Layer | Source | Destination (project mode) |
|---|---|---|
| 1. Skills (113 incl. 24 `principle-*`) | `.agents/skills/` | `<target>/.agents/skills/` |
| 2. Rules docs (8) | `.agents/rules/` | `<target>/.agents/rules/` |
| 3. Commands (23 `/sdlc*` + 10 `/addyosmani/*`) | `.opencode/commands/` | `<target>/.opencode/commands/` |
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
# CLEAN_PROFILE: config_docs=4 agents_total=18 sdlc_agents=11 sdlc_commands=23
# CLEAN_PROFILE: PASS
```

It starts a throwaway server with temp `HOME`/`XDG_*`/`OPENCODE_CONFIG_DIR` and a free port, runs `opencode debug config` + `debug agents` + `GET /api/command`, asserts 11 `sdlc-*` agents and 23 `sdlc*` commands, then tears everything down. Without `--check` it just execs `opencode` under the isolated profile.

## Opt-In Local Hooks

`lefthook.yml` wires `pre-push` → `./scripts/local-ci.sh`. This repo does **not** install lefthook or register git hooks; enable manually if you have lefthook:

```sh
lefthook install   # your choice; not required by this pack
```

## Post-Install Checklist

1. `./scripts/local-ci.sh` in the pack repo → all checks PASS.
2. Open the target repo in OpenCode v2.6.7 → `/sdlc` resolves, 11 agents listed.
3. Confirm vendored integrity after any move: `python3 scripts/verify_vendor_integrity.py`.
