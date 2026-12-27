#!/bin/sh
# 4-layer pack installer with multi-harness export: opencode (canonical) + 7 adapter harnesses.
set -eu
SRC="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="."
GLOBAL_MODE=0
DRY_RUN=0
FORCE=0
INCLUDE_VENDOR=0
INCLUDE_SCRIPTS=0
INCLUDE_CHECKLISTS=0
NO_AGENTS_MD=0
NO_SKILLS=0
HARNESS="opencode"
SKILL_TIER="full"
PROFILE_ARGS=""
PROFILE_NAMES=""
while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="${2:?missing target}"; shift 2 ;;
    --harness) HARNESS="${2:?missing harness}"; shift 2 ;;
    --skill-tier) SKILL_TIER="${2:?missing tier}"; shift 2 ;;
    --profile)
      PROFILE_ARGS="$PROFILE_ARGS --profile ${2:?missing profile}"
      PROFILE_NAMES="$PROFILE_NAMES $(echo "$2" | tr ',' ' ')"
      shift 2 ;;
    --global) GLOBAL_MODE=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --force) FORCE=1; shift ;;
    --no-skills) NO_SKILLS=1; shift ;;
    --include-vendor) INCLUDE_VENDOR=1; shift ;;
    --include-scripts) INCLUDE_SCRIPTS=1; shift ;;
    --include-checklists) INCLUDE_CHECKLISTS=1; shift ;;
    --no-agents-md) NO_AGENTS_MD=1; shift ;;
    -h|--help)
      sed -n '2p' "$0"
      printf '%s\n' "Options: --target DIR --harness NAME|all --skill-tier core|standard|full --profile NAME --global --dry-run --force --no-skills --no-agents-md --include-vendor --include-scripts --include-checklists"
      exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done
case "$HARNESS" in
  all) HARNESSES="opencode claude codex antigravity cursor copilot gemini windsurf" ;;
  opencode|claude|codex|antigravity|cursor|copilot|gemini|windsurf) HARNESSES="$HARNESS" ;;
  *) echo "Unknown harness: $HARNESS (choose opencode|claude|codex|antigravity|cursor|copilot|gemini|windsurf|all)" >&2; exit 2 ;;
esac
case "$SKILL_TIER" in
  core|standard|full) ;;
  *) echo "Unknown skill tier: $SKILL_TIER (choose core|standard|full)" >&2; exit 2 ;;
esac
NEED_PY=0
EXPORT_PY=0
for h in $HARNESSES; do
  if [ "$h" = "opencode" ]; then
    [ "$SKILL_TIER" = "full" ] || NEED_PY=1
  else
    NEED_PY=1
    EXPORT_PY=1
  fi
done
if [ "$NEED_PY" -eq 1 ]; then
  command -v python3 >/dev/null 2>&1 || { echo "FAIL: python3 required for harness export" >&2; exit 1; }
  python3 -c 'import yaml' 2>/dev/null || { echo "FAIL: PyYAML required for harness export" >&2; exit 1; }
fi

if [ "$GLOBAL_MODE" -eq 1 ]; then
  ROOT_DIR="$HOME/.config/opencode"
else
  ROOT_DIR="$(cd "$TARGET" 2>/dev/null && pwd || echo "$TARGET")"
fi
# Mode-aware root for a managed relative path (preserves legacy opencode destinations).
root_of() {
  p="$1"
  if [ "$GLOBAL_MODE" -eq 1 ]; then
    case "$p" in
      .opencode/*) echo "$ROOT_DIR/$p" ;;
      *) echo "$HOME/$p" ;;
    esac
  else
    echo "$ROOT_DIR/$p"
  fi
}
# Managed relative paths per harness (skills gated by --no-skills).
managed_for() {
  case "$1" in
    opencode)
      if [ "$NO_SKILLS" -eq 0 ]; then echo ".agents/skills"; fi
      echo ".agents/rules"; echo ".opencode/commands"; echo ".opencode/agents" ;;
    claude) echo ".claude"; echo "CLAUDE.md" ;;
    codex)
      echo ".codex"
      if [ "$NO_SKILLS" -eq 0 ]; then echo ".agents/skills"; fi ;;
    antigravity)
      echo ".agents/workflows"
      if [ "$NO_SKILLS" -eq 0 ]; then echo ".agents/skills"; fi ;;
    cursor)
      echo ".cursor"
      if [ "$NO_SKILLS" -eq 0 ]; then echo ".agents/skills"; fi ;;
    copilot)
      echo ".github/prompts"; echo ".github/copilot-instructions.md"
      if [ "$NO_SKILLS" -eq 0 ]; then echo ".agents/skills"; fi ;;
    gemini)
      echo ".gemini"; echo "GEMINI.md"
      if [ "$NO_SKILLS" -eq 0 ]; then echo ".agents/skills"; fi ;;
    windsurf)
      echo ".windsurf"
      if [ "$NO_SKILLS" -eq 0 ]; then echo ".agents/skills"; fi ;;
  esac
}
MANAGED=" .opencode/skills"
for h in $HARNESSES; do
  for p in $(managed_for "$h"); do
    case " $MANAGED " in *" $p "*) ;; *) MANAGED="$MANAGED $p" ;; esac
  done
done
if [ -n "$PROFILE_ARGS" ]; then
  MANAGED="$MANAGED .sdlc-profile.json docs/profile.md"
  case " $PROFILE_ARGS " in *" android "*|*",android"*|*"android,"*)
    MANAGED="$MANAGED docs/profiles/android.md" ;;
  esac
fi

SKILLS_DST="$(root_of .agents/skills)"
RULES_DST="$(root_of .agents/rules)"
CMDS_DST="$(root_of .opencode/commands)"
AGENTS_DST="$(root_of .opencode/agents)"
OWN_SKILLS_DST="$(root_of .opencode/skills)"
AGENTS_MD_DST="$ROOT_DIR/AGENTS.md"
VENDOR_DST="$ROOT_DIR/vendor"
SRC_SKILLS_COUNT="$(find "$SRC/.agents/skills" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')"
SRC_RULES_COUNT="$(find "$SRC/.agents/rules" -type f | wc -l | tr -d ' ')"
SRC_CUSTOM_CMDS_COUNT="$(find "$SRC/.opencode/commands" -maxdepth 1 -name 'sdlc*.md' | wc -l | tr -d ' ')"
SRC_UPSTREAM_CMDS_COUNT="$(find "$SRC/.opencode/commands/addyosmani" -maxdepth 1 -name '*.md' | wc -l | tr -d ' ')"
SRC_AGENTS_COUNT="$(find "$SRC/.opencode/agents" -maxdepth 1 \( -name 'sdlc-*.md' -o -name 'egm-*.md' \) | wc -l | tr -d ' ')"
PROFILE_DISPLAY="$(echo "$PROFILE_NAMES" | tr -s ' ' | sed 's/^ *//; s/ *$//; s/ /,/g')"
echo "INSTALL_PLAN: harness=$HARNESS skills=$([ "$NO_SKILLS" -eq 1 ] && echo off || echo on) skill_tier=$SKILL_TIER rules=$SRC_RULES_COUNT commands=$((SRC_CUSTOM_CMDS_COUNT + SRC_UPSTREAM_CMDS_COUNT)) agents=$SRC_AGENTS_COUNT profiles=${PROFILE_DISPLAY:-none}"
echo "  managed paths:$MANAGED"
if [ "$NEED_PY" -eq 1 ]; then
  echo "  adapters -> generated by scripts/export_harnesses.py (flat into target)"
fi
if [ "$NO_AGENTS_MD" -eq 0 ]; then echo "  AGENTS.md     -> $AGENTS_MD_DST"; fi
if [ "$INCLUDE_VENDOR" -eq 1 ]; then echo "  vendor/       -> $VENDOR_DST (optional)"; fi
if [ "$INCLUDE_SCRIPTS" -eq 1 ]; then echo "  scripts/      -> $ROOT_DIR/scripts (5 guardrail helpers)"; fi
if [ "$INCLUDE_CHECKLISTS" -eq 1 ]; then
  echo "  checklists/   -> $ROOT_DIR (docs/checklists/security-gate.md, docs/checklists/ui-review.md, docs/checklists/review-lean.md, templates/SPEC-DELTA.md, templates/SUBAGENT_BRIEF.md)"
fi
if [ "$DRY_RUN" -eq 1 ]; then
  if [ -n "$PROFILE_ARGS" ]; then
    python3 "$SRC/scripts/apply_profile.py" --target "$ROOT_DIR" $PROFILE_ARGS --dry-run
  fi
  echo "DRY_RUN: target unchanged"
  exit 0
fi
backup_label() {
  case "$1" in
    .agents/skills) echo "agents-skills" ;;
    .agents/rules) echo "agents-rules" ;;
    .opencode/commands) echo "opencode-commands" ;;
    .opencode/agents) echo "opencode-agents" ;;
    *) echo "$1" | tr './' '--' | sed 's/^-//' ;;
  esac
}
if [ "$FORCE" -eq 0 ]; then
  for p in $MANAGED; do
    if [ -e "$(root_of "$p")" ]; then
      echo "FAIL: $(root_of "$p") already exists (use --force to back up and replace)" >&2
      exit 1
    fi
  done
else
  TS="$(date +%Y%m%d-%H%M%S)"
  BACKUP="$ROOT_DIR/.sdlc-install-backup-$TS"
  mkdir -p "$BACKUP"
  for p in $MANAGED; do
    d="$(root_of "$p")"
    if [ -e "$d" ]; then
      cp -R "$d" "$BACKUP/$(backup_label "$p")"
      rm -rf "$d"
    fi
  done
  echo "BACKUP: $BACKUP"
fi
copy_skills_tier() {
  dst="$1"
  mkdir -p "$dst"
  if [ "$SKILL_TIER" = "full" ]; then
    cp -R "$SRC/.agents/skills/." "$dst/"
    echo "  skills=$SRC_SKILLS_COUNT/$SRC_SKILLS_COUNT tier=full skipped=0"
    return
  fi
  python3 - "$SRC" "$SKILL_TIER" "$dst" $PROFILE_NAMES <<'PY'
import json, shutil, sys
from pathlib import Path
src, tier, dst = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
names = set(json.loads((src / "profiles/skill-tiers.json").read_text())[tier])
if tier == "standard":
    for prof in sys.argv[4:]:
        p = src / "profiles" / f"{prof}.json"
        if p.is_file():
            names.update(json.loads(p.read_text()).get("recommended_skills", []))
available = sorted(d.name for d in (src / ".agents/skills").iterdir()
                   if d.is_dir() and (d / "SKILL.md").is_file())
chosen = [n for n in available if n in names]
for n in chosen:
    shutil.copytree(src / ".agents/skills" / n, dst / n, dirs_exist_ok=True)
print(f"  skills={len(chosen)}/{len(available)} tier={tier} skipped={len(available) - len(chosen)}")
PY
}
case " $HARNESSES " in *" opencode "*)
  if [ "$NO_SKILLS" -eq 0 ]; then
    copy_skills_tier "$SKILLS_DST"
  fi
  mkdir -p "$RULES_DST" "$CMDS_DST" "$AGENTS_DST"
  cp -R "$SRC/.agents/rules/." "$RULES_DST/"
  set -- "$SRC/.opencode/commands"/sdlc*.md
  if [ -e "$1" ]; then cp -R "$@" "$CMDS_DST/"; fi
  cp -R "$SRC/.opencode/commands/addyosmani" "$CMDS_DST/"
  cp -R "$SRC/.opencode/agents"/sdlc-*.md "$SRC/.opencode/agents"/egm-*.md "$AGENTS_DST/"
  mkdir -p "$OWN_SKILLS_DST"
  cp -R "$SRC/.opencode/skills/." "$OWN_SKILLS_DST/"
  ;;
esac
if [ "$EXPORT_PY" -eq 1 ]; then
  EXPORT_SKILLS=""
  [ "$NO_SKILLS" -eq 1 ] || EXPORT_SKILLS="--include-skills"
  SKIP_AGENTS_MD=""
  [ "$NO_AGENTS_MD" -eq 1 ] && SKIP_AGENTS_MD="--skip-agents-md" || true
  TIER_ARGS="--skill-tier $SKILL_TIER"
  [ -n "$PROFILE_DISPLAY" ] && TIER_ARGS="$TIER_ARGS --profile $PROFILE_DISPLAY" || true
  if [ "$HARNESS" = "all" ]; then
    python3 "$SRC/scripts/export_harnesses.py" --harness all --flat --out "$ROOT_DIR" $EXPORT_SKILLS $SKIP_AGENTS_MD $TIER_ARGS
  else
    python3 "$SRC/scripts/export_harnesses.py" --harness "$HARNESS" --flat --out "$ROOT_DIR" $EXPORT_SKILLS $SKIP_AGENTS_MD $TIER_ARGS
  fi
fi
if [ "$NO_AGENTS_MD" -eq 0 ]; then cp -R "$SRC/AGENTS.md" "$AGENTS_MD_DST"; fi
if [ "$INCLUDE_VENDOR" -eq 1 ]; then
  cp -R "$SRC/vendor" "$VENDOR_DST"
else
  # Runtime-required personas referenced by all 6 egm-* Goldfish subagents.
  mkdir -p "$VENDOR_DST/agents/egm"
  for f in codebase_details.md comprehension.md design_critic.md inventive_catalyst.md synthesizer.md zoom_out.md; do
    cp -R "$SRC/vendor/agents/egm/$f" "$VENDOR_DST/agents/egm/$f"
  done
fi
if [ "$INCLUDE_SCRIPTS" -eq 1 ]; then
  mkdir -p "$ROOT_DIR/scripts"
  for f in check_protected_diff.py sanitize_untrusted.py check_verify_drift.py check_careful.py prove_run.py; do
    cp -R "$SRC/scripts/$f" "$ROOT_DIR/scripts/$f"
  done
fi
if [ "$INCLUDE_CHECKLISTS" -eq 1 ]; then
  for f in docs/checklists/security-gate.md docs/checklists/ui-review.md docs/checklists/review-lean.md templates/SPEC-DELTA.md templates/SUBAGENT_BRIEF.md; do
    mkdir -p "$ROOT_DIR/$(dirname "$f")"
    cp -R "$SRC/$f" "$ROOT_DIR/$f"
  done
fi
if [ -n "$PROFILE_ARGS" ]; then
  PROFILE_FORCE=""
  [ "$FORCE" -eq 1 ] && PROFILE_FORCE="--force" || true
  python3 "$SRC/scripts/apply_profile.py" --target "$ROOT_DIR" $PROFILE_ARGS $PROFILE_FORCE
  case " $PROFILE_ARGS " in *" android "*|*",android"*|*"android,"*)
    mkdir -p "$ROOT_DIR/docs/profiles"
    cp -R "$SRC/docs/profiles/android.md" "$ROOT_DIR/docs/profiles/android.md" ;;
  esac
fi
if command -v python3 >/dev/null 2>&1; then
  PACK_SHA="$(git -C "$SRC" rev-parse HEAD 2>/dev/null || echo unknown)"
  python3 - "$ROOT_DIR" "$PACK_SHA" "$HARNESS" "$SKILL_TIER" "$INCLUDE_SCRIPTS" "$INCLUDE_CHECKLISTS" "$INCLUDE_VENDOR" "$NO_AGENTS_MD" "$MANAGED" "$PROFILE_DISPLAY" <<'PY'
import datetime, hashlib, json, sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
pack_sha, harness, skill_tier = sys.argv[2], sys.argv[3], sys.argv[4]
inc_scripts = sys.argv[5] == "1"
inc_checklists = sys.argv[6] == "1"
inc_vendor = sys.argv[7] == "1"
no_agents_md = sys.argv[8] == "1"
managed = sys.argv[9].split()
profiles = [p for p in sys.argv[10].split(",") if p]

paths = list(managed)
if not no_agents_md:
    paths.append("AGENTS.md")
if inc_vendor:
    paths.append("vendor")
else:
    paths.append("vendor/agents/egm")
if inc_scripts:
    paths.extend(f"scripts/{f}" for f in (
        "check_protected_diff.py", "sanitize_untrusted.py",
        "check_verify_drift.py", "check_careful.py", "prove_run.py",
    ))
if inc_checklists:
    paths.extend((
        "docs/checklists/security-gate.md", "docs/checklists/ui-review.md",
        "docs/checklists/review-lean.md", "templates/SPEC-DELTA.md",
        "templates/SUBAGENT_BRIEF.md",
    ))

managed_hashes = {}
for rel in paths:
    p = root / rel
    if not p.exists():
        continue
    files = sorted(f for f in p.rglob("*") if f.is_file()) if p.is_dir() else [p]
    for f in files:
        key = f.relative_to(root).as_posix()
        if key not in managed_hashes:
            managed_hashes[key] = hashlib.sha256(f.read_bytes()).hexdigest()

stamp = {
    "schema_version": 1,
    "pack_sha": pack_sha,
    "installed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    "harness": harness,
    "profiles": profiles,
    "skill_tier": skill_tier,
    "include_scripts": inc_scripts,
    "include_checklists": inc_checklists,
    "include_vendor": inc_vendor,
    "managed_hashes": dict(sorted(managed_hashes.items())),
}
(root / ".sdlc-install.json").write_text(json.dumps(stamp, indent=2) + "\n", encoding="utf-8")
PY
else
  echo "WARN: python3 not found; skipping .sdlc-install.json stamp" >&2
fi
echo "HARNESS SUMMARY (target: $ROOT_DIR; counts are files; shared: .opencode/skills, vendor/agents/egm, AGENTS.md)"
for h in $HARNESSES; do
  total=0
  layers=""
  for p in $(managed_for "$h"); do
    d="$(root_of "$p")"
    if [ -d "$d" ]; then n="$(find "$d" -type f | wc -l | tr -d ' ')"
    elif [ -e "$d" ]; then n=1
    else n=0; fi
    total=$((total + n))
    if [ "$p" = ".agents/skills" ] && [ -d "$d" ]; then
      nd="$(find "$d" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ')"
      layers="$layers $p=${n}f/${nd}d"
    else
      layers="$layers $p=$n"
    fi
  done
  printf '  %-12s files=%-6s%s\n' "$h" "$total" "$layers"
done
