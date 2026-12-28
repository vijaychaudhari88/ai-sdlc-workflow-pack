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
CHECK_UPGRADE=0
UPGRADE=0
DETECT=0
JSON_OUT=0
FAIL_ON_CONFLICT=0
PRESET=""
HARNESS_SET=0
SKILL_TIER_SET=0
PROFILE_SET=0
INCLUDE_SCRIPTS_SET=0
INCLUDE_CHECKLISTS_SET=0
INCLUDE_VENDOR_SET=0
NO_AGENTS_MD_SET=0
NO_SKILLS_SET=0
while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="${2:?missing target}"; shift 2 ;;
    --harness) HARNESS="${2:?missing harness}"; HARNESS_SET=1; shift 2 ;;
    --skill-tier) SKILL_TIER="${2:?missing tier}"; SKILL_TIER_SET=1; shift 2 ;;
    --profile)
      PROFILE_ARGS="$PROFILE_ARGS --profile ${2:?missing profile}"
      PROFILE_NAMES="$PROFILE_NAMES $(echo "$2" | tr ',' ' ')"
      PROFILE_SET=1
      shift 2 ;;
    --global) GLOBAL_MODE=1; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    --force) FORCE=1; shift ;;
    --check-upgrade) CHECK_UPGRADE=1; shift ;;
    --upgrade) UPGRADE=1; shift ;;
    --detect) DETECT=1; shift ;;
    --json) JSON_OUT=1; shift ;;
    --fail-on-conflict) FAIL_ON_CONFLICT=1; shift ;;
    --preset) PRESET="${2:?missing preset}"; shift 2 ;;
    --no-skills) NO_SKILLS=1; NO_SKILLS_SET=1; shift ;;
    --include-vendor) INCLUDE_VENDOR=1; INCLUDE_VENDOR_SET=1; shift ;;
    --include-scripts) INCLUDE_SCRIPTS=1; INCLUDE_SCRIPTS_SET=1; shift ;;
    --include-checklists) INCLUDE_CHECKLISTS=1; INCLUDE_CHECKLISTS_SET=1; shift ;;
    --no-agents-md) NO_AGENTS_MD=1; NO_AGENTS_MD_SET=1; shift ;;
    -h|--help)
      sed -n '2p' "$0"
      printf '%s\n' "Options: --target DIR --harness NAME|all --skill-tier core|standard|full --preset recommended --profile NAME --global --detect --json --dry-run --force --check-upgrade --upgrade --fail-on-conflict --no-skills --no-agents-md --include-vendor --include-scripts --include-checklists"
      exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done
if [ -n "$PRESET" ]; then
  case "$PRESET" in
    recommended)
      [ "$SKILL_TIER_SET" -eq 0 ] && SKILL_TIER="standard"
      [ "$INCLUDE_SCRIPTS_SET" -eq 0 ] && INCLUDE_SCRIPTS=1
      [ "$INCLUDE_CHECKLISTS_SET" -eq 0 ] && INCLUDE_CHECKLISTS=1
      ;;
    *) echo "Unknown preset: $PRESET (choose recommended)" >&2; exit 2 ;;
  esac
fi
if [ "$DETECT" -eq 1 ]; then
  command -v python3 >/dev/null 2>&1 || { echo "FAIL: python3 required for --detect" >&2; exit 1; }
  if [ "$JSON_OUT" -eq 1 ]; then
    exec python3 "$SRC/scripts/detect_target.py" --target "$TARGET" --json
  else
    exec python3 "$SRC/scripts/detect_target.py" --target "$TARGET"
  fi
fi
if [ "$GLOBAL_MODE" -eq 1 ] && [ "$PROFILE_SET" -eq 1 ]; then
  echo "FAIL: --global cannot be combined with --profile (profiles belong per project, not in \$HOME/.config/opencode)" >&2
  exit 2
fi
if [ "$CHECK_UPGRADE" -eq 1 ] && [ "$UPGRADE" -eq 1 ]; then
  echo "FAIL: --check-upgrade and --upgrade are mutually exclusive" >&2
  exit 2
fi
# Pure-POSIX helpers shared across upgrade and fresh install modes.
resolve_path() {
  _p="$1"
  case "$_p" in
    /*) _abs="$_p" ;;
    *) _abs="$(pwd -P)/$_p" ;;
  esac
  _tail=""
  _anc="$_abs"
  while [ ! -d "$_anc" ]; do
    _base="$(basename "$_anc")"
    _parent="$(dirname "$_anc")"
    if [ "$_parent" = "$_anc" ]; then
      break
    fi
    if [ -n "$_tail" ]; then
      _tail="$_base/$_tail"
    else
      _tail="$_base"
    fi
    _anc="$_parent"
  done
  _real="$(cd "$_anc" 2>/dev/null && pwd -P || echo "$_anc")"
  if [ -n "$_tail" ]; then
    _out="$_real"
    case "$-" in *f*) _noglob=1 ;; *) _noglob=0 ;; esac
    set -f
    _old_ifs="$IFS"
    IFS="/"
    for _seg in $_tail; do
      case "$_seg" in
        ""|".") ;;
        "..")
          if [ "$_out" != "/" ]; then
            _out="$(dirname "$_out")"
          fi
          ;;
        *)
          if [ "$_out" = "/" ]; then
            _out="/$_seg"
          else
            _out="$_out/$_seg"
          fi
          ;;
      esac
    done
    IFS="$_old_ifs"
    [ "$_noglob" -eq 0 ] && set +f
    echo "$_out"
  else
    echo "$_real"
  fi
}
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
check_no_symlink() {
  base="$1"
  rel="$2"
  cur="$base"
  case "$-" in *f*) _noglob=1 ;; *) _noglob=0 ;; esac
  set -f
  old_ifs="$IFS"
  IFS="/"
  for seg in $rel; do
    [ -n "$seg" ] || continue
    cur="$cur/$seg"
    if [ -L "$cur" ]; then
      IFS="$old_ifs"
      [ "$_noglob" -eq 0 ] && set +f
      echo "FAIL: refusing symlink destination: $cur (remove or replace symlink manually)" >&2
      exit 1
    fi
  done
  IFS="$old_ifs"
  [ "$_noglob" -eq 0 ] && set +f
}
if [ "$CHECK_UPGRADE" -eq 1 ] || [ "$UPGRADE" -eq 1 ]; then
  command -v python3 >/dev/null 2>&1 || { echo "FAIL: python3 required for --check-upgrade/--upgrade" >&2; exit 1; }
  if [ "$GLOBAL_MODE" -eq 1 ]; then
    UPG_ROOT="$HOME/.config/opencode"
  else
    UPG_ROOT="$(resolve_path "$TARGET")"
  fi
  check_no_symlink "$UPG_ROOT" ".sdlc-install.json"
  STAMP_FILE="$UPG_ROOT/.sdlc-install.json"
  if [ ! -f "$STAMP_FILE" ]; then
    echo "FAIL: $STAMP_FILE not found (run a normal install first)" >&2
    exit 1
  fi
  TMP_BASE="${TMPDIR:-/tmp}"
  STAGE_DIR="$(mktemp -d "$TMP_BASE/sdlc-upgrade-stage-XXXXXX")"
  trap 'rm -rf "$STAGE_DIR"' EXIT INT TERM
  # Resolve flags from .sdlc-install.json with explicit CLI overrides, then stage via subprocess (no eval).
  python3 - "$SRC/scripts/install.sh" "$STAGE_DIR" "$STAMP_FILE" "$HARNESS_SET" "$HARNESS" "$SKILL_TIER_SET" "$SKILL_TIER" "$PROFILE_SET" "$PROFILE_NAMES" "$INCLUDE_SCRIPTS_SET" "$INCLUDE_SCRIPTS" "$INCLUDE_CHECKLISTS_SET" "$INCLUDE_CHECKLISTS" "$INCLUDE_VENDOR_SET" "$INCLUDE_VENDOR" "$NO_AGENTS_MD_SET" "$NO_AGENTS_MD" "$NO_SKILLS_SET" "$NO_SKILLS" <<'PY'
import json, subprocess, sys
installer, stage_dir, stamp_file = sys.argv[1], sys.argv[2], sys.argv[3]
stamp = json.loads(open(stamp_file, encoding="utf-8").read())
h_set, h_cli = sys.argv[4] == "1", sys.argv[5]
t_set, t_cli = sys.argv[6] == "1", sys.argv[7]
p_set, p_cli = sys.argv[8] == "1", sys.argv[9]
is_set, is_cli = sys.argv[10] == "1", sys.argv[11] == "1"
ic_set, ic_cli = sys.argv[12] == "1", sys.argv[13] == "1"
iv_set, iv_cli = sys.argv[14] == "1", sys.argv[15] == "1"
na_set, na_cli = sys.argv[16] == "1", sys.argv[17] == "1"
ns_set, ns_cli = sys.argv[18] == "1", sys.argv[19] == "1"

harness = h_cli if h_set else str(stamp.get("harness") or "opencode")
tier = t_cli if t_set else str(stamp.get("skill_tier") or "full")
profiles = [x for x in p_cli.split() if x] if p_set else list(stamp.get("profiles") or [])
inc_scripts = is_cli if is_set else bool(stamp.get("include_scripts"))
inc_checklists = ic_cli if ic_set else bool(stamp.get("include_checklists"))
inc_vendor = iv_cli if iv_set else bool(stamp.get("include_vendor"))
old_hashes = stamp.get("managed_hashes") or {}
no_agents_md = na_cli if na_set else ("AGENTS.md" not in old_hashes)
if ns_set:
    no_skills = ns_cli
elif harness == "opencode" and not any(k.startswith(".agents/skills/") for k in old_hashes):
    no_skills = True
else:
    no_skills = False

cmd = ["sh", installer, "--target", stage_dir, "--harness", harness, "--skill-tier", tier]
if profiles:
    cmd.extend(["--profile", ",".join(profiles)])
if inc_scripts:
    cmd.append("--include-scripts")
if inc_checklists:
    cmd.append("--include-checklists")
if inc_vendor:
    cmd.append("--include-vendor")
if no_agents_md:
    cmd.append("--no-agents-md")
if no_skills:
    cmd.append("--no-skills")
proc = subprocess.run(cmd, shell=False, capture_output=True, text=True)
if proc.returncode != 0:
    sys.stderr.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    sys.exit(proc.returncode)
PY
  UPG_MODE="check"
  [ "$UPGRADE" -eq 1 ] && UPG_MODE="apply"
  python3 - "$UPG_ROOT" "$STAGE_DIR" "$STAMP_FILE" "$UPG_MODE" "$JSON_OUT" "$FAIL_ON_CONFLICT" "$GLOBAL_MODE" "$HOME" <<'PY'
import hashlib, json, os, shutil, stat, sys, datetime
from pathlib import Path

root = Path(sys.argv[1]).resolve()
stage = Path(sys.argv[2]).resolve()
stamp_path = Path(sys.argv[3]).resolve()
apply_mode = sys.argv[4] == "apply"
json_out = sys.argv[5] == "1"
fail_on_conflict = sys.argv[6] == "1"
global_mode = sys.argv[7] == "1"
home = Path(sys.argv[8]).resolve()

EXTRA_PREFIXES = ("vendor/", "scripts/", "docs/", "templates/", ".opencode/")

def base_for(rel):
    if global_mode and rel != "AGENTS.md" and not rel.startswith(EXTRA_PREFIXES):
        return home
    return root

def assert_no_symlink_rel(base, rel):
    cur = base
    for seg in Path(rel).parts:
        cur = cur / seg
        if cur.is_symlink():
            raise RuntimeError(f"refusing symlink destination: {cur}")

def safe_write_bytes(base, rel, data, mode=0o644):
    assert_no_symlink_rel(base, rel)
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(path), flags, mode)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)

old_stamp = json.loads(stamp_path.read_text(encoding="utf-8"))
new_stamp = json.loads((stage / ".sdlc-install.json").read_text(encoding="utf-8"))
old_hashes = dict(old_stamp.get("managed_hashes") or {})

def sha256_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

staged_files = {}
for p in sorted(stage.rglob("*")):
    if not p.is_file():
        continue
    rel = p.relative_to(stage).as_posix()
    if rel == ".sdlc-install.json":
        continue
    staged_files[rel] = p

all_keys = sorted(set(old_hashes) | set(staged_files))
updates, new_files, conflicts, stale, unchanged = [], [], [], [], []
next_hashes = {}

for rel in all_keys:
    old_h = old_hashes.get(rel)
    disk_p = base_for(rel) / rel
    disk_h = sha256_file(disk_p) if (disk_p.is_file() and not disk_p.is_symlink()) else None
    stg_p = staged_files.get(rel)
    stg_h = sha256_file(stg_p) if stg_p is not None else None

    if stg_h is None:
        if disk_h is not None:
            stale.append(rel)
            next_hashes[rel] = old_h
        continue

    if disk_h == stg_h:
        unchanged.append(rel)
        next_hashes[rel] = stg_h
    elif old_h is None:
        if disk_h is None:
            new_files.append(rel)
            next_hashes[rel] = stg_h
        else:
            conflicts.append(("USER_COLLISION", rel))
    elif disk_h == old_h:
        updates.append(rel)
        next_hashes[rel] = stg_h
    else:
        conflicts.append(("LOCAL_MODIFICATION", rel))
        next_hashes[rel] = old_h

if not json_out:
    print(
        f"UPGRADE_PLAN: updates={len(updates)} new={len(new_files)} "
        f"conflicts={len(conflicts)} stale={len(stale)} unchanged={len(unchanged)}"
    )
    for rel in updates:
        print(f"  SAFE_UPDATE         {rel}")
    for rel in new_files:
        print(f"  NEW_FILE            {rel}")
    for kind, rel in conflicts:
        print(f"  {kind:19s} {rel}")
    if stale:
        print("STALE_MANAGED_FILES:")
        for rel in stale:
            print(f"  {rel}")

pack_new_files = []
backup_dir = None
if apply_mode:
    try:
        # Pre-flight symlink checks before any backup or write.
        assert_no_symlink_rel(root, ".sdlc-install.json")
        for rel in updates + new_files:
            assert_no_symlink_rel(base_for(rel), rel)
        for _, rel in conflicts:
            assert_no_symlink_rel(base_for(rel), f"{rel}.pack-new")

        if updates:
            ts = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
            backup_rel = f".sdlc-install-backup-{ts}"
            assert_no_symlink_rel(root, backup_rel)
            backup_dir = root / backup_rel
            backup_dir.mkdir(parents=True, exist_ok=True)
            for rel in updates:
                src_p = base_for(rel) / rel
                b_rel = f"{backup_rel}/{rel}"
                safe_write_bytes(root, b_rel, src_p.read_bytes(), stat.S_IMODE(src_p.stat().st_mode))
            if not json_out:
                print(f"BACKUP: {backup_dir}")

        for rel in updates + new_files:
            src_p = staged_files[rel]
            safe_write_bytes(base_for(rel), rel, src_p.read_bytes(), stat.S_IMODE(src_p.stat().st_mode))

        for kind, rel in conflicts:
            pnew_rel = f"{rel}.pack-new"
            src_p = staged_files[rel]
            safe_write_bytes(base_for(rel), pnew_rel, src_p.read_bytes(), stat.S_IMODE(src_p.stat().st_mode))
            pack_new_files.append(pnew_rel)
            if not json_out:
                print(f"  WROTE_PACK_NEW      {pnew_rel}")

        updated_stamp = {
            "schema_version": 1,
            "pack_sha": new_stamp.get("pack_sha", "unknown"),
            "installed_at": new_stamp.get("installed_at"),
            "harness": new_stamp.get("harness"),
            "profiles": new_stamp.get("profiles", []),
            "skill_tier": new_stamp.get("skill_tier"),
            "include_scripts": new_stamp.get("include_scripts", False),
            "include_checklists": new_stamp.get("include_checklists", False),
            "include_vendor": new_stamp.get("include_vendor", False),
            "managed_hashes": dict(sorted(next_hashes.items())),
        }
        safe_write_bytes(root, ".sdlc-install.json", (json.dumps(updated_stamp, indent=2) + "\n").encode("utf-8"), 0o644)
    except (RuntimeError, OSError) as exc:
        sys.stderr.write(f"FAIL: {exc}\n")
        sys.exit(1)

if json_out:
    status = "conflicts" if conflicts else ("updates_available" if (not apply_mode and (updates or new_files)) else "ok")
    print(json.dumps({
        "mode": "apply" if apply_mode else "check",
        "status": status,
        "target": str(root),
        "updates": updates,
        "new_files": new_files,
        "conflicts": [{"kind": k, "path": r} for k, r in conflicts],
        "stale_files": stale,
        "pack_new_files": pack_new_files,
        "unchanged_count": len(unchanged),
        "backup_dir": str(backup_dir) if backup_dir else None,
    }, indent=2))

if fail_on_conflict and conflicts:
    sys.exit(3)
PY
  exit $?
fi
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
  ROOT_DIR="$(resolve_path "$TARGET")"
fi
SRC_REAL="$(cd "$SRC" && pwd -P)"
if [ "$GLOBAL_MODE" -eq 0 ]; then
  case "$ROOT_DIR/" in
    "$SRC_REAL/"*)
      echo "FAIL: refusing to install into the pack repository itself ($ROOT_DIR is inside $SRC_REAL). Pass --target /path/to/your-repo" >&2
      exit 2 ;;
  esac
fi
if [ "$GLOBAL_MODE" -eq 0 ]; then
  case " $HARNESSES " in *" copilot "*)
    GIT_TOP="$(git -C "$ROOT_DIR" rev-parse --show-toplevel 2>/dev/null || true)"
    if [ -n "$GIT_TOP" ]; then
      GIT_TOP_REAL="$(cd "$GIT_TOP" 2>/dev/null && pwd -P || echo "$GIT_TOP")"
      if [ "$GIT_TOP_REAL" != "$ROOT_DIR" ]; then
        echo "WARN: copilot reads .github/ from git root ($GIT_TOP_REAL), not nested target ($ROOT_DIR)" >&2
      fi
    fi ;;
  esac
fi
if [ "$NO_SKILLS" -eq 0 ] && [ "$GLOBAL_MODE" -eq 0 ]; then
  if [ -e "$ROOT_DIR/skills-lock.json" ]; then
    echo "WARN: existing skills-lock.json detected in $ROOT_DIR; consider --no-skills to avoid double-loading" >&2
  fi
fi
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
      echo ".agents/workflows"; echo ".agents/rules"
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
  echo "  checklists/   -> $ROOT_DIR (docs/checklists/security-gate.md, docs/checklists/ui-review.md, docs/checklists/review-lean.md, docs/checklists/digital-twin.md, templates/SPEC-DELTA.md, templates/SUBAGENT_BRIEF.md, templates/TICKET.md, templates/MERGE_EVIDENCE.md)"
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
EXTRA_PATHS=""
if [ "$NO_AGENTS_MD" -eq 0 ]; then EXTRA_PATHS="$EXTRA_PATHS AGENTS.md"; fi
if [ "$INCLUDE_VENDOR" -eq 1 ]; then
  EXTRA_PATHS="$EXTRA_PATHS vendor"
else
  for f in codebase_details.md comprehension.md design_critic.md inventive_catalyst.md synthesizer.md zoom_out.md; do
    EXTRA_PATHS="$EXTRA_PATHS vendor/agents/egm/$f"
  done
fi
if [ "$INCLUDE_SCRIPTS" -eq 1 ]; then
  for f in check_protected_diff.py sanitize_untrusted.py check_verify_drift.py check_careful.py prove_run.py; do
    EXTRA_PATHS="$EXTRA_PATHS scripts/$f"
  done
fi
if [ "$INCLUDE_CHECKLISTS" -eq 1 ]; then
  EXTRA_PATHS="$EXTRA_PATHS docs/checklists/security-gate.md docs/checklists/ui-review.md docs/checklists/review-lean.md docs/checklists/digital-twin.md templates/SPEC-DELTA.md templates/SUBAGENT_BRIEF.md templates/TICKET.md templates/MERGE_EVIDENCE.md"
fi
# Symlink escape guard runs unconditionally (even under --force).
for p in $MANAGED; do
  if [ "$GLOBAL_MODE" -eq 1 ]; then
    case "$p" in
      .opencode/*) check_no_symlink "$ROOT_DIR" "$p" ;;
      *) check_no_symlink "$HOME" "$p" ;;
    esac
  else
    check_no_symlink "$ROOT_DIR" "$p"
  fi
done
for p in $EXTRA_PATHS; do
  check_no_symlink "$ROOT_DIR" "$p"
done
check_no_symlink "$ROOT_DIR" ".sdlc-install.json"
if [ "$FORCE" -eq 0 ]; then
  for p in $MANAGED; do
    if [ -e "$(root_of "$p")" ]; then
      echo "FAIL: $(root_of "$p") already exists (use --force to back up and replace)" >&2
      exit 1
    fi
  done
  for p in $EXTRA_PATHS; do
    if [ -e "$ROOT_DIR/$p" ]; then
      echo "FAIL: $ROOT_DIR/$p already exists (use --force to back up and replace)" >&2
      exit 1
    fi
  done
else
  TS="$(date +%Y%m%d-%H%M%S)"
  BACKUP_REL=".sdlc-install-backup-$TS"
  check_no_symlink "$ROOT_DIR" "$BACKUP_REL"
  BACKUP="$ROOT_DIR/$BACKUP_REL"
  mkdir -p "$BACKUP"
  for p in $MANAGED; do
    if [ "$GLOBAL_MODE" -eq 1 ]; then
      case "$p" in
        .opencode/*) check_no_symlink "$ROOT_DIR" "$p" ;;
        *) check_no_symlink "$HOME" "$p" ;;
      esac
    else
      check_no_symlink "$ROOT_DIR" "$p"
    fi
    d="$(root_of "$p")"
    if [ -e "$d" ]; then
      cp -R "$d" "$BACKUP/$(backup_label "$p")"
      rm -rf "$d"
    fi
  done
  for p in $EXTRA_PATHS; do
    check_no_symlink "$ROOT_DIR" "$p"
    d="$ROOT_DIR/$p"
    if [ -e "$d" ]; then
      mkdir -p "$BACKUP/$(dirname "$p")"
      cp -R "$d" "$BACKUP/$p"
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
  for f in docs/checklists/security-gate.md docs/checklists/ui-review.md docs/checklists/review-lean.md docs/checklists/digital-twin.md templates/SPEC-DELTA.md templates/SUBAGENT_BRIEF.md templates/TICKET.md templates/MERGE_EVIDENCE.md; do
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
  python3 - "$ROOT_DIR" "$PACK_SHA" "$HARNESS" "$SKILL_TIER" "$INCLUDE_SCRIPTS" "$INCLUDE_CHECKLISTS" "$INCLUDE_VENDOR" "$NO_AGENTS_MD" "$MANAGED" "$PROFILE_DISPLAY" "$GLOBAL_MODE" "$HOME" <<'PY'
import datetime, hashlib, json, os, sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
pack_sha, harness, skill_tier = sys.argv[2], sys.argv[3], sys.argv[4]
inc_scripts = sys.argv[5] == "1"
inc_checklists = sys.argv[6] == "1"
inc_vendor = sys.argv[7] == "1"
no_agents_md = sys.argv[8] == "1"
managed = sys.argv[9].split()
profiles = [p for p in sys.argv[10].split(",") if p]
global_mode = sys.argv[11] == "1"
home = Path(sys.argv[12]).resolve()

def base_for(rel, is_extra=False):
    if global_mode and not is_extra and not rel.startswith(".opencode/"):
        return home
    return root

def safe_write_stamp(base, rel, data):
    cur = base
    for seg in Path(rel).parts:
        cur = cur / seg
        if cur.is_symlink():
            raise RuntimeError(f"refusing symlink destination: {cur}")
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(path), flags, 0o644)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)

paths = [(m, False) for m in managed]
if not no_agents_md:
    paths.append(("AGENTS.md", True))
if inc_vendor:
    paths.append(("vendor", True))
else:
    paths.append(("vendor/agents/egm", True))
if inc_scripts:
    paths.extend((f"scripts/{f}", True) for f in (
        "check_protected_diff.py", "sanitize_untrusted.py",
        "check_verify_drift.py", "check_careful.py", "prove_run.py",
    ))
if inc_checklists:
    paths.extend((f, True) for f in (
        "docs/checklists/security-gate.md", "docs/checklists/ui-review.md",
        "docs/checklists/review-lean.md", "docs/checklists/digital-twin.md",
        "templates/SPEC-DELTA.md", "templates/SUBAGENT_BRIEF.md",
        "templates/TICKET.md", "templates/MERGE_EVIDENCE.md",
    ))

managed_hashes = {}
for rel, is_extra in paths:
    base = base_for(rel, is_extra)
    p = base / rel
    if not p.exists() or p.is_symlink():
        continue
    files = sorted(f for f in p.rglob("*") if f.is_file() and not f.is_symlink()) if p.is_dir() else [p]
    for f in files:
        key = f.relative_to(base).as_posix()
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
try:
    safe_write_stamp(root, ".sdlc-install.json", (json.dumps(stamp, indent=2) + "\n").encode("utf-8"))
except (RuntimeError, OSError) as exc:
    sys.stderr.write(f"FAIL: {exc}\n")
    sys.exit(1)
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
