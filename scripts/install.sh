#!/bin/sh
# 4-layer pack installer: original skills, original principles, original + custom commands, 11 SDLC agents.
set -eu
SRC="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="."
GLOBAL_MODE=0
DRY_RUN=0
FORCE=0
INCLUDE_VENDOR=0
NO_AGENTS_MD=0
while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="${2:?missing target}"; shift 2 ;;
    --global) GLOBAL_MODE=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --force) FORCE=1; shift ;;
    --include-vendor) INCLUDE_VENDOR=1; shift ;;
    --no-agents-md) NO_AGENTS_MD=1; shift ;;
    -h|--help) sed -n '2p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done
if [ "$GLOBAL_MODE" -eq 1 ]; then
  DEST_AGENTS="$HOME/.agents"
  DEST_OPENCODE="$HOME/.config/opencode"
  ROOT_DIR="$HOME/.config/opencode"
else
  ROOT_DIR="$(cd "$TARGET" 2>/dev/null && pwd || echo "$TARGET")"
  DEST_AGENTS="$ROOT_DIR/.agents"
  DEST_OPENCODE="$ROOT_DIR/.opencode"
fi
SKILLS_DST="$DEST_AGENTS/skills"
RULES_DST="$DEST_AGENTS/rules"
CMDS_DST="$DEST_OPENCODE/commands"
AGENTS_DST="$DEST_OPENCODE/agents"
AGENTS_MD_DST="$ROOT_DIR/AGENTS.md"
VENDOR_DST="$ROOT_DIR/vendor"
SRC_SKILLS_COUNT="$(find "$SRC/.agents/skills" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')"
SRC_RULES_COUNT="$(find "$SRC/.agents/rules" -type f | wc -l | tr -d ' ')"
SRC_CUSTOM_CMDS_COUNT="$(find "$SRC/.opencode/commands" -maxdepth 1 -name 'sdlc*.md' | wc -l | tr -d ' ')"
SRC_UPSTREAM_CMDS_COUNT="$(find "$SRC/.opencode/commands/addyosmani" -maxdepth 1 -name '*.md' | wc -l | tr -d ' ')"
SRC_AGENTS_COUNT="$(find "$SRC/.opencode/agents" -maxdepth 1 -name 'sdlc-*.md' | wc -l | tr -d ' ')"
echo "INSTALL_PLAN: skills=$SRC_SKILLS_COUNT rules=$SRC_RULES_COUNT commands=$((SRC_CUSTOM_CMDS_COUNT + SRC_UPSTREAM_CMDS_COUNT)) agents=$SRC_AGENTS_COUNT"
echo "  layer1 skills -> $SKILLS_DST"
echo "  layer2 rules  -> $RULES_DST"
echo "  layer3 cmds   -> $CMDS_DST (custom=$SRC_CUSTOM_CMDS_COUNT upstream=$SRC_UPSTREAM_CMDS_COUNT)"
echo "  layer4 agents -> $AGENTS_DST"
if [ "$NO_AGENTS_MD" -eq 0 ]; then echo "  AGENTS.md     -> $AGENTS_MD_DST"; fi
if [ "$INCLUDE_VENDOR" -eq 1 ]; then echo "  vendor/       -> $VENDOR_DST (optional)"; fi
if [ "$DRY_RUN" -eq 1 ]; then
  echo "DRY_RUN: target unchanged"
  exit 0
fi
if [ "$FORCE" -eq 0 ]; then
  for d in "$SKILLS_DST" "$RULES_DST" "$CMDS_DST" "$AGENTS_DST"; do
    if [ -e "$d" ]; then
      echo "FAIL: $d already exists (use --force to back up and replace)" >&2
      exit 1
    fi
  done
else
  TS="$(date +%Y%m%d-%H%M%S)"
  BACKUP="$ROOT_DIR/.sdlc-install-backup-$TS"
  mkdir -p "$BACKUP"
  for pair in "agents-skills:$SKILLS_DST" "agents-rules:$RULES_DST" "opencode-commands:$CMDS_DST" "opencode-agents:$AGENTS_DST"; do
    label="${pair%%:*}"
    d="${pair#*:}"
    if [ -e "$d" ]; then
      cp -R "$d" "$BACKUP/$label"
      rm -rf "$d"
    fi
  done
  echo "BACKUP: $BACKUP"
fi
mkdir -p "$SKILLS_DST" "$RULES_DST" "$CMDS_DST" "$AGENTS_DST"
cp -R "$SRC/.agents/skills/." "$SKILLS_DST/"
cp -R "$SRC/.agents/rules/." "$RULES_DST/"
set -- "$SRC/.opencode/commands"/sdlc*.md
if [ -e "$1" ]; then cp -R "$@" "$CMDS_DST/"; fi
cp -R "$SRC/.opencode/commands/addyosmani" "$CMDS_DST/"
cp -R "$SRC/.opencode/agents"/sdlc-*.md "$AGENTS_DST/"
if [ "$NO_AGENTS_MD" -eq 0 ]; then cp -R "$SRC/AGENTS.md" "$AGENTS_MD_DST"; fi
if [ "$INCLUDE_VENDOR" -eq 1 ]; then cp -R "$SRC/vendor" "$VENDOR_DST"; fi
echo "INSTALLED: skills=$(find "$SKILLS_DST" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ') rules=$(find "$RULES_DST" -type f | wc -l | tr -d ' ') commands=$(find "$CMDS_DST" -name '*.md' | wc -l | tr -d ' ') agents=$(find "$AGENTS_DST" -name 'sdlc-*.md' | wc -l | tr -d ' ')"
