#!/bin/sh
# 4-layer pack installer with universal Tier 0 core + multi-harness export (v2 stamp, --preset full default).
set -eu
SRC="$(cd "$(dirname "$0")/.." && pwd)"
TARGET="."
GLOBAL_MODE=0
DRY_RUN=0
FORCE=0
INCLUDE_VENDOR=0
INCLUDE_SCRIPTS=0
INCLUDE_CHECKLISTS=0
INCLUDE_HOOKS=0
INCLUDE_CONTROL_PLANES=0
NO_AGENTS_MD=0
NO_SKILLS=0
HARNESS="universal"
HARNESS_RAW=""
HARNESS_LIST=""
SKILL_TIER="full"
PROFILE_ARGS=""
PROFILE_NAMES=""
CHECK_UPGRADE=0
UPGRADE=0
DETECT=0
JSON_OUT=0
FAIL_ON_CONFLICT=0
PRESET=""
CLAUDE_MD="auto"
COMMAND_VIEW="full"
ALIASES_IN_SLIM=0
ANTIGRAVITY_LEGACY_WORKFLOWS=0
ANTIGRAVITY_AGENTS=1
ANTIGRAVITY_HIDE_VENDORED_SLASH="auto"
INCLUDE_LEGACY_COMMANDS=0
CODEX_OPENAI_YAML=0
LINK_SKILLS=0
LOCAL_EXCLUDE=0
HARNESS_SET=0
SKILL_TIER_SET=0
PROFILE_SET=0
INCLUDE_SCRIPTS_SET=0
INCLUDE_CHECKLISTS_SET=0
INCLUDE_VENDOR_SET=0
INCLUDE_HOOKS_SET=0
INCLUDE_CONTROL_PLANES_SET=0
NO_AGENTS_MD_SET=0
NO_SKILLS_SET=0
CLAUDE_MD_SET=0
COMMAND_VIEW_SET=0
ALIASES_IN_SLIM_SET=0
AG_LEGACY_WF_SET=0
AG_AGENTS_SET=0
AG_HIDE_SLASH_SET=0
INC_LEGACY_CMDS_SET=0
CODEX_YAML_SET=0
LINK_SKILLS_SET=0
PRESET_SET=0

SCRIPT_FILES="check_protected_diff.py sanitize_untrusted.py check_verify_drift.py check_careful.py prove_run.py handoff.py"
CHECKLIST_FILES="docs/checklists/security-gate.md docs/checklists/ui-review.md docs/checklists/ui-native.md docs/checklists/ui-craft.md docs/checklists/review-lean.md docs/checklists/digital-twin.md docs/checklists/token-economy.md templates/SPEC-DELTA.md templates/SUBAGENT_BRIEF.md templates/TICKET.md templates/MERGE_EVIDENCE.md"
CHECKLIST_COUNT="$(set -f; set -- $CHECKLIST_FILES; echo $#)"
HOOK_FILES=".githooks/pre-commit .githooks/pre-push"
CLI_ALL_HARNESSES="opencode claude codex antigravity cursor copilot gemini windsurf"

while [ $# -gt 0 ]; do
  case "$1" in
    --target) TARGET="${2:?missing target}"; shift 2 ;;
    --harness)
      if [ -n "$HARNESS_LIST" ]; then
        HARNESS_LIST="$HARNESS_LIST,${2:?missing harness}"
      else
        HARNESS_LIST="${2:?missing harness}"
      fi
      HARNESS_SET=1
      shift 2 ;;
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
    --preset) PRESET="${2:?missing preset}"; PRESET_SET=1; shift 2 ;;
    --no-skills) NO_SKILLS=1; NO_SKILLS_SET=1; shift ;;
    --include-vendor) INCLUDE_VENDOR=1; INCLUDE_VENDOR_SET=1; shift ;;
    --no-vendor) INCLUDE_VENDOR=0; INCLUDE_VENDOR_SET=1; shift ;;
    --include-scripts) INCLUDE_SCRIPTS=1; INCLUDE_SCRIPTS_SET=1; shift ;;
    --no-scripts) INCLUDE_SCRIPTS=0; INCLUDE_SCRIPTS_SET=1; shift ;;
    --include-checklists) INCLUDE_CHECKLISTS=1; INCLUDE_CHECKLISTS_SET=1; shift ;;
    --no-checklists) INCLUDE_CHECKLISTS=0; INCLUDE_CHECKLISTS_SET=1; shift ;;
    --include-hooks) INCLUDE_HOOKS=1; INCLUDE_HOOKS_SET=1; shift ;;
    --no-hooks) INCLUDE_HOOKS=0; INCLUDE_HOOKS_SET=1; shift ;;
    --include-control-planes) INCLUDE_CONTROL_PLANES=1; INCLUDE_CONTROL_PLANES_SET=1; shift ;;
    --no-control-planes) INCLUDE_CONTROL_PLANES=0; INCLUDE_CONTROL_PLANES_SET=1; shift ;;
    --no-agents-md) NO_AGENTS_MD=1; NO_AGENTS_MD_SET=1; shift ;;
    --claude-md) CLAUDE_MD="${2:?missing claude-md mode}"; CLAUDE_MD_SET=1; shift 2 ;;
    --command-view) COMMAND_VIEW="${2:?missing command-view}"; COMMAND_VIEW_SET=1; shift 2 ;;
    --aliases-in-slim) ALIASES_IN_SLIM=1; ALIASES_IN_SLIM_SET=1; shift ;;
    --antigravity-legacy-workflows) ANTIGRAVITY_LEGACY_WORKFLOWS=1; AG_LEGACY_WF_SET=1; shift ;;
    --no-antigravity-agents) ANTIGRAVITY_AGENTS=0; AG_AGENTS_SET=1; shift ;;
    --antigravity-hide-vendored-slash) ANTIGRAVITY_HIDE_VENDORED_SLASH="on"; AG_HIDE_SLASH_SET=1; shift ;;
    --no-antigravity-hide-vendored-slash) ANTIGRAVITY_HIDE_VENDORED_SLASH="off"; AG_HIDE_SLASH_SET=1; shift ;;
    --include-legacy-commands) INCLUDE_LEGACY_COMMANDS=1; INC_LEGACY_CMDS_SET=1; shift ;;
    --codex-openai-yaml) CODEX_OPENAI_YAML=1; CODEX_YAML_SET=1; shift ;;
    --link-skills) LINK_SKILLS=1; LINK_SKILLS_SET=1; shift ;;
    --local-exclude) LOCAL_EXCLUDE=1; shift ;;
    -h|--help)
      sed -n '2p' "$0"
      printf '%s\n' "Options:"
      printf '%s\n' "  --target DIR                    Target repository root (default: .)"
      printf '%s\n' "  --preset full|recommended|minimal  Install preset (default: full)"
      printf '%s\n' "  --harness LIST|all              universal (default), dsh, opencode, claude, codex, antigravity, cursor, copilot, gemini, windsurf, all, or comma/repeated list"
      printf '%s\n' "                                  Note: --harness all mirrors skills into .claude/skills/ unless --link-skills is set (POSIX)"
      printf '%s\n' "  --skill-tier core|standard|full Skill tier override"
      printf '%s\n' "  --profile NAME[,NAME]           Project-type overlay (repeatable or comma-separated)"
      printf '%s\n' "  --include-scripts|--no-scripts  Toggle 6 runtime helper scripts (incl. handoff.py)"
      printf '%s\n' "  --include-checklists|--no-checklists  Toggle distilled checklists & templates (${CHECKLIST_COUNT} files)"
      printf '%s\n' "  --include-vendor|--no-vendor    Toggle full vendor/ archive (pstack stays dormant; --no-vendor keeps 6 EGM personas required by egm-* subagents)"
      printf '%s\n' "  --include-hooks|--no-hooks      Toggle .githooks/ templates (does NOT mutate git config)"
      printf '%s\n' "  --include-control-planes|--no-control-planes  Toggle docs/CONTROL_PLANES.md (default: tracks --include-hooks)"
      printf '%s\n' "  --claude-md auto|on|off         Emit CLAUDE.md when claude selected (default: auto)"
      printf '%s\n' "  --command-view full|slim        full (default: all 25+56+10 commands / 63 skills) or slim (4 entry commands)"
      printf '%s\n' "  --aliases-in-slim               Include 56 numbered aliases alongside the 4 slim entry commands"
      printf '%s\n' "  --antigravity-legacy-workflows  Emit legacy .agents/workflows/*.md for antigravity"
      printf '%s\n' "  --no-antigravity-agents         Skip emitting .agents/agents/*.md for antigravity"
      printf '%s\n' "  --antigravity-hide-vendored-slash | --no-antigravity-hide-vendored-slash"
      printf '%s\n' "                                  Toggle disable-slash-command: true on vendored copies (default: ON solo antigravity, OFF multi-harness)"
      printf '%s\n' "  --include-legacy-commands       Emit legacy commands/workflows for claude, cursor, windsurf"
      printf '%s\n' "  --codex-openai-yaml             Emit agents/openai.yaml sidecar for codex alias skills"
      printf '%s\n' "  --link-skills                   POSIX opt-in: symlink .claude/skills -> ../.agents/skills"
      printf '%s\n' "  --local-exclude                 Append installed dot-dirs, .sdlc-install.json, .sdlc-state/ to .git/info/exclude"
      printf '%s\n' "  --no-skills --no-agents-md      Explicit opt-outs"
      printf '%s\n' "  --global --detect --json --dry-run --force --check-upgrade --upgrade --fail-on-conflict"
      exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

case "$CLAUDE_MD" in
  auto|on|off) ;;
  *) echo "Unknown --claude-md mode: $CLAUDE_MD (choose auto|on|off)" >&2; exit 2 ;;
esac
case "$COMMAND_VIEW" in
  full|slim) ;;
  *) echo "Unknown --command-view: $COMMAND_VIEW (choose full|slim)" >&2; exit 2 ;;
esac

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

# Resolve preset defaults for fresh installs (upgrade/check-upgrade resolve from stamp instead).
if [ "$CHECK_UPGRADE" -eq 0 ] && [ "$UPGRADE" -eq 0 ]; then
  [ "$PRESET_SET" -eq 0 ] && PRESET="full"
  case "$PRESET" in
    full)
      [ "$SKILL_TIER_SET" -eq 0 ] && SKILL_TIER="full"
      [ "$INCLUDE_SCRIPTS_SET" -eq 0 ] && INCLUDE_SCRIPTS=1
      [ "$INCLUDE_CHECKLISTS_SET" -eq 0 ] && INCLUDE_CHECKLISTS=1
      [ "$INCLUDE_VENDOR_SET" -eq 0 ] && INCLUDE_VENDOR=1
      [ "$INCLUDE_HOOKS_SET" -eq 0 ] && INCLUDE_HOOKS=1
      [ "$INCLUDE_CONTROL_PLANES_SET" -eq 0 ] && { [ "$INCLUDE_HOOKS" -eq 1 ] && INCLUDE_CONTROL_PLANES=1 || INCLUDE_CONTROL_PLANES=0; }
      ;;
    recommended)
      [ "$SKILL_TIER_SET" -eq 0 ] && SKILL_TIER="standard"
      [ "$INCLUDE_SCRIPTS_SET" -eq 0 ] && INCLUDE_SCRIPTS=1
      [ "$INCLUDE_CHECKLISTS_SET" -eq 0 ] && INCLUDE_CHECKLISTS=1
      [ "$INCLUDE_HOOKS_SET" -eq 0 ] && INCLUDE_HOOKS=1
      [ "$INCLUDE_VENDOR_SET" -eq 0 ] && INCLUDE_VENDOR=0
      [ "$INCLUDE_CONTROL_PLANES_SET" -eq 0 ] && { [ "$INCLUDE_HOOKS" -eq 1 ] && INCLUDE_CONTROL_PLANES=1 || INCLUDE_CONTROL_PLANES=0; }
      ;;
    minimal)
      [ "$SKILL_TIER_SET" -eq 0 ] && SKILL_TIER="core"
      [ "$INCLUDE_SCRIPTS_SET" -eq 0 ] && INCLUDE_SCRIPTS=0
      [ "$INCLUDE_CHECKLISTS_SET" -eq 0 ] && INCLUDE_CHECKLISTS=0
      [ "$INCLUDE_VENDOR_SET" -eq 0 ] && INCLUDE_VENDOR=0
      [ "$INCLUDE_HOOKS_SET" -eq 0 ] && INCLUDE_HOOKS=0
      [ "$INCLUDE_CONTROL_PLANES_SET" -eq 0 ] && { [ "$INCLUDE_HOOKS" -eq 1 ] && INCLUDE_CONTROL_PLANES=1 || INCLUDE_CONTROL_PLANES=0; }
      ;;
    *) echo "Unknown preset: $PRESET (choose full|recommended|minimal)" >&2; exit 2 ;;
  esac
  PRESET_DISPLAY="$PRESET"
  case "$PRESET" in
    full)
      if [ "$SKILL_TIER" != "full" ] || [ "$INCLUDE_SCRIPTS" -ne 1 ] || [ "$INCLUDE_CHECKLISTS" -ne 1 ] || [ "$INCLUDE_VENDOR" -ne 1 ] || [ "$INCLUDE_HOOKS" -ne 1 ]; then
        PRESET_DISPLAY="full (custom)"
      fi ;;
    recommended)
      if [ "$SKILL_TIER" != "standard" ] || [ "$INCLUDE_SCRIPTS" -ne 1 ] || [ "$INCLUDE_CHECKLISTS" -ne 1 ] || [ "$INCLUDE_VENDOR" -ne 0 ] || [ "$INCLUDE_HOOKS" -ne 1 ]; then
        PRESET_DISPLAY="recommended (custom)"
      fi ;;
    minimal)
      if [ "$SKILL_TIER" != "core" ] || [ "$INCLUDE_SCRIPTS" -ne 0 ] || [ "$INCLUDE_CHECKLISTS" -ne 0 ] || [ "$INCLUDE_VENDOR" -ne 0 ] || [ "$INCLUDE_HOOKS" -ne 0 ]; then
        PRESET_DISPLAY="minimal (custom)"
      fi ;;
  esac
elif [ "$PRESET_SET" -eq 1 ]; then
  case "$PRESET" in
    full|recommended|minimal) ;;
    *) echo "Unknown preset: $PRESET (choose full|recommended|minimal)" >&2; exit 2 ;;
  esac
fi

if [ "$GLOBAL_MODE" -eq 1 ] && [ "$HARNESS_SET" -eq 0 ]; then
  HARNESS_LIST="opencode"
fi
if [ "$HARNESS_SET" -eq 1 ] || [ -n "$HARNESS_LIST" ]; then
  HARNESS="$HARNESS_LIST"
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

# Normalize harness list into space-separated expanded HARNESSES and canonical HARNESS_CSV.
parse_harnesses() {
  _raw="$1"
  _expanded=""
  _csv=""
  _saw_all=0
  _old_ifs="$IFS"
  IFS=","
  for _tok in $_raw; do
    _t="$(echo "$_tok" | tr -d '[:space:]')"
    [ -n "$_t" ] || continue
    if [ "$_t" = "all" ]; then
      _saw_all=1
      for _ch in $CLI_ALL_HARNESSES; do
        case " $_expanded " in *" $_ch "*) ;; *) _expanded="$_expanded $_ch" ;; esac
      done
    else
      case "$_t" in
        devin) _t="windsurf" ;;
      esac
      _valid=0
      case "$_t" in
        universal|dsh|opencode|claude|codex|antigravity|cursor|copilot|gemini|windsurf) _valid=1 ;;
        *)
          if command -v python3 >/dev/null 2>&1 && [ -f "$SRC/data/harnesses.json" ]; then
            _canon="$(python3 - "$SRC/data/harnesses.json" "$_t" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
tok = sys.argv[2]
tok = (d.get("aliases") or {}).get(tok, tok)
if tok in (d.get("first_class") or {}) or tok in (d.get("additional") or {}):
    print(tok)
PY
)"
            if [ -n "$_canon" ]; then _t="$_canon"; _valid=1; fi
          fi ;;
      esac
      if [ "$_valid" -eq 1 ]; then
        case " $_expanded " in *" $_t "*) ;; *)
          _expanded="$_expanded $_t"
          if [ -n "$_csv" ]; then _csv="$_csv,$_t"; else _csv="$_t"; fi
        ;; esac
      else
        IFS="$_old_ifs"
        echo "Unknown harness: $_t (choose from data/harnesses.json or all)" >&2
        exit 2
      fi
    fi
  done
  IFS="$_old_ifs"
  _expanded="$(echo "$_expanded" | sed 's/^ *//; s/ *$//')"
  if [ -z "$_expanded" ]; then
    echo "FAIL: empty --harness list" >&2
    exit 2
  fi
  HARNESSES="$_expanded"
  if [ "$_saw_all" -eq 1 ] && [ "$_raw" = "all" ]; then
    HARNESS_CSV="all"
  else
    HARNESS_CSV="$(echo "$_expanded" | tr ' ' ',')"
  fi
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

  # Resolve flags from v1 or v2 .sdlc-install.json with explicit CLI overrides, then stage (no eval).
  python3 - "$SRC/scripts/install.sh" "$STAGE_DIR" "$STAMP_FILE" \
    "$HARNESS_SET" "$HARNESS" \
    "$SKILL_TIER_SET" "$SKILL_TIER" \
    "$PROFILE_SET" "$PROFILE_NAMES" \
    "$INCLUDE_SCRIPTS_SET" "$INCLUDE_SCRIPTS" \
    "$INCLUDE_CHECKLISTS_SET" "$INCLUDE_CHECKLISTS" \
    "$INCLUDE_VENDOR_SET" "$INCLUDE_VENDOR" \
    "$INCLUDE_HOOKS_SET" "$INCLUDE_HOOKS" \
    "$INCLUDE_CONTROL_PLANES_SET" "$INCLUDE_CONTROL_PLANES" \
    "$NO_AGENTS_MD_SET" "$NO_AGENTS_MD" \
    "$NO_SKILLS_SET" "$NO_SKILLS" \
    "$CLAUDE_MD_SET" "$CLAUDE_MD" \
    "$LINK_SKILLS_SET" "$LINK_SKILLS" \
    "$PRESET_SET" "$PRESET" \
    "$COMMAND_VIEW_SET" "$COMMAND_VIEW" \
    "$ALIASES_IN_SLIM_SET" "$ALIASES_IN_SLIM" \
    "$AG_LEGACY_WF_SET" "$ANTIGRAVITY_LEGACY_WORKFLOWS" \
    "$AG_AGENTS_SET" "$ANTIGRAVITY_AGENTS" \
    "$AG_HIDE_SLASH_SET" "$ANTIGRAVITY_HIDE_VENDORED_SLASH" \
    "$INC_LEGACY_CMDS_SET" "$INCLUDE_LEGACY_COMMANDS" \
    "$CODEX_YAML_SET" "$CODEX_OPENAI_YAML" \
    "$SCRIPT_FILES" "$CHECKLIST_FILES" <<'PY'
import json, subprocess, sys

installer, stage_dir, stamp_file = sys.argv[1], sys.argv[2], sys.argv[3]
stamp = json.loads(open(stamp_file, encoding="utf-8").read())

def arg_pair(i):
    return sys.argv[i] == "1", sys.argv[i + 1]

h_set, h_cli = arg_pair(4)
t_set, t_cli = arg_pair(6)
p_set, p_cli = arg_pair(8)
is_set, is_cli = arg_pair(10)
ic_set, ic_cli = arg_pair(12)
iv_set, iv_cli = arg_pair(14)
ih_set, ih_cli = arg_pair(16)
icp_set, icp_cli = arg_pair(18)
na_set, na_cli = arg_pair(20)
ns_set, ns_cli = arg_pair(22)
cm_set, cm_cli = arg_pair(24)
ls_set, ls_cli = arg_pair(26)
pr_set, pr_cli = arg_pair(28)
cv_set, cv_cli = arg_pair(30)
ais_set, ais_cli = arg_pair(32)
alw_set, alw_cli = arg_pair(34)
aa_set, aa_cli = arg_pair(36)
ahs_set, ahs_cli = arg_pair(38)
ilc_set, ilc_cli = arg_pair(40)
cy_set, cy_cli = arg_pair(42)
script_files = set(sys.argv[44].split())
checklist_files = set(sys.argv[45].split())

old_hashes = stamp.get("managed_hashes") or {}
v = int(stamp.get("schema_version") or 1)
if h_set:
    harness = h_cli
elif v >= 2 and stamp.get("harnesses"):
    harness = ",".join(str(x) for x in stamp["harnesses"])
else:
    harness = str(stamp.get("harness") or "opencode")

harnesses_list = [x.strip() for x in harness.split(",") if x.strip()]
preset = pr_cli if pr_set else str(stamp.get("preset") or "")
tier = t_cli if t_set else str(stamp.get("skill_tier") or "full")
profiles = [x for x in p_cli.split() if x] if p_set else list(stamp.get("profiles") or [])

if is_set:
    inc_scripts = (is_cli == "1")
elif "include_scripts" in stamp:
    inc_scripts = bool(stamp["include_scripts"])
else:
    inc_scripts = any(f"scripts/{fn}" in old_hashes for fn in script_files)

if ic_set:
    inc_checklists = (ic_cli == "1")
elif "include_checklists" in stamp:
    inc_checklists = bool(stamp["include_checklists"])
else:
    inc_checklists = any(
        p.startswith("docs/checklists/") or p in checklist_files for p in old_hashes
    )

NON_EGM_VENDOR_PREFIXES = (
    "vendor/automations/",
    "vendor/playbooks/",
    "vendor/skills-skipped/",
    "vendor/commands/",
    "vendor/principles/",
    "vendor/checklists/",
)
if iv_set:
    inc_vendor = (iv_cli == "1")
elif "include_vendor" in stamp:
    inc_vendor = bool(stamp["include_vendor"])
else:
    inc_vendor = any(p.startswith(NON_EGM_VENDOR_PREFIXES) for p in old_hashes)

inc_hooks = (ih_cli == "1") if ih_set else bool(stamp.get("include_hooks", False))
if icp_set:
    inc_cp = (icp_cli == "1")
elif "include_control_planes" in stamp:
    inc_cp = bool(stamp["include_control_planes"])
else:
    inc_cp = ("docs/CONTROL_PLANES.md" in old_hashes)

if na_set:
    no_agents_md = (na_cli == "1")
elif "include_agents_md" in stamp:
    no_agents_md = not bool(stamp["include_agents_md"])
else:
    no_agents_md = ("AGENTS.md" not in old_hashes)

if ns_set:
    no_skills = (ns_cli == "1")
elif "include_skills" in stamp:
    no_skills = not bool(stamp["include_skills"])
elif any(h in ("opencode", "universal", "dsh") for h in harnesses_list) and not any(
    k.startswith(".agents/skills/") for k in old_hashes
):
    no_skills = True
else:
    no_skills = False

if cm_set:
    claude_md = cm_cli
elif "claude_md" in stamp:
    claude_md = str(stamp["claude_md"])
elif "claude" in harnesses_list and "CLAUDE.md" not in old_hashes:
    claude_md = "off"
else:
    claude_md = "auto"

link_skills = (ls_cli == "1") if ls_set else bool(stamp.get("link_skills", False))
command_view = cv_cli if cv_set else str(stamp.get("command_view") or "full")
if command_view not in ("full", "slim"):
    sys.stderr.write(f"FAIL: invalid command_view {command_view!r} (choose full|slim)\n")
    sys.exit(2)
aliases_in_slim = (ais_cli == "1") if ais_set else bool(stamp.get("aliases_in_slim", False))
ag_legacy_wf = (alw_cli == "1") if alw_set else bool(stamp.get("antigravity_legacy_workflows", False))
ag_agents = (aa_cli == "1") if aa_set else bool(stamp.get("antigravity_agents", True))
if ahs_set:
    ag_hide_slash = ahs_cli
elif "antigravity_hide_vendored_slash" in stamp:
    ag_hide_slash = "on" if stamp["antigravity_hide_vendored_slash"] is True else ("off" if stamp["antigravity_hide_vendored_slash"] is False else "auto")
else:
    ag_hide_slash = "auto"
inc_legacy_cmds = (ilc_cli == "1") if ilc_set else bool(stamp.get("include_legacy_commands", False))
codex_yaml = (cy_cli == "1") if cy_set else bool(stamp.get("codex_openai_yaml", False))

# Preserve explicit booleans so the new --preset full default never silently enables
# unrequested layers when upgrading a v1 or minimal/recommended install.
cmd = ["sh", installer, "--target", stage_dir, "--harness", harness, "--skill-tier", tier]
cmd.extend(["--preset", preset if preset else "minimal"])
if profiles:
    cmd.extend(["--profile", ",".join(profiles)])
cmd.append("--include-scripts" if inc_scripts else "--no-scripts")
cmd.append("--include-checklists" if inc_checklists else "--no-checklists")
cmd.append("--include-vendor" if inc_vendor else "--no-vendor")
cmd.append("--include-hooks" if inc_hooks else "--no-hooks")
cmd.append("--include-control-planes" if inc_cp else "--no-control-planes")
cmd.extend(["--claude-md", claude_md, "--command-view", command_view])
if aliases_in_slim:
    cmd.append("--aliases-in-slim")
if ag_legacy_wf:
    cmd.append("--antigravity-legacy-workflows")
if not ag_agents:
    cmd.append("--no-antigravity-agents")
if ag_hide_slash == "on":
    cmd.append("--antigravity-hide-vendored-slash")
elif ag_hide_slash == "off":
    cmd.append("--no-antigravity-hide-vendored-slash")
if inc_legacy_cmds:
    cmd.append("--include-legacy-commands")
if codex_yaml:
    cmd.append("--codex-openai-yaml")
if no_agents_md:
    cmd.append("--no-agents-md")
if no_skills:
    cmd.append("--no-skills")
if link_skills:
    cmd.append("--link-skills")

proc = subprocess.run(cmd, shell=False, capture_output=True, text=True)
if proc.returncode != 0:
    sys.stderr.write(proc.stdout)
    sys.stderr.write(proc.stderr)
    sys.exit(proc.returncode)
PY

  UPG_MODE="check"
  [ "$UPGRADE" -eq 1 ] && UPG_MODE="apply"
  python3 - "$UPG_ROOT" "$STAGE_DIR" "$STAMP_FILE" "$UPG_MODE" "$JSON_OUT" "$FAIL_ON_CONFLICT" "$GLOBAL_MODE" "$HOME" "$PRESET_SET" <<'PY'
import datetime, hashlib, json, os, stat, sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
stage = Path(sys.argv[2]).resolve()
stamp_path = Path(sys.argv[3]).resolve()
apply_mode = sys.argv[4] == "apply"
json_out = sys.argv[5] == "1"
fail_on_conflict = sys.argv[6] == "1"
global_mode = sys.argv[7] == "1"
home = Path(sys.argv[8]).resolve()
preset_set = sys.argv[9] == "1"

EXTRA_PREFIXES = ("vendor/", "scripts/", "docs/", "templates/", ".opencode/", ".githooks/")

def base_for(rel):
    if global_mode and rel != "AGENTS.md" and not rel.startswith(EXTRA_PREFIXES):
        return home
    return root

old_stamp = json.loads(stamp_path.read_text(encoding="utf-8"))
new_stamp = json.loads((stage / ".sdlc-install.json").read_text(encoding="utf-8"))
old_hashes = dict(old_stamp.get("managed_hashes") or {})
old_symlinks = dict(old_stamp.get("managed_symlinks") or {})
new_symlinks = dict(new_stamp.get("managed_symlinks") or {})

def assert_no_symlink_rel(base, rel, allowed_symlinks=None):
    allowed_symlinks = allowed_symlinks or {}
    cur = base
    parts = Path(rel).parts
    for idx, seg in enumerate(parts):
        cur = cur / seg
        prefix = "/".join(parts[: idx + 1])
        if cur.is_symlink():
            if prefix in allowed_symlinks and os.readlink(cur) == allowed_symlinks[prefix]:
                raise RuntimeError(f"refusing to write through declared symlink: {cur}")
            raise RuntimeError(f"refusing symlink destination: {cur}")

def safe_write_bytes(base, rel, data, mode=0o644):
    assert_no_symlink_rel(base, rel)
    path = base / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(path), flags, mode)
    with os.fdopen(fd, "wb") as fh:
        fh.write(data)

def sha256_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

staged_files = {}
for p in sorted(stage.rglob("*")):
    if p.is_symlink() or not p.is_file():
        continue
    rel = p.relative_to(stage).as_posix()
    if rel == ".sdlc-install.json":
        continue
    if any(rel == s or rel.startswith(s + "/") for s in new_symlinks):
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

# Check declared managed symlinks (e.g. .claude/skills -> ../.agents/skills).
symlink_actions = []
for sym_rel, expected_target in sorted(new_symlinks.items()):
    disk_sym = base_for(sym_rel) / sym_rel
    if disk_sym.is_symlink():
        actual = os.readlink(disk_sym)
        if actual != expected_target:
            conflicts.append(("SYMLINK_MISMATCH", sym_rel))
    elif disk_sym.exists():
        conflicts.append(("USER_COLLISION", sym_rel))
    else:
        symlink_actions.append((sym_rel, expected_target))

if not json_out:
    print(
        f"UPGRADE_PLAN: updates={len(updates)} new={len(new_files)} "
        f"conflicts={len(conflicts)} stale={len(stale)} unchanged={len(unchanged)} "
        f"symlinks={len(symlink_actions)}"
    )
    for rel in updates:
        print(f"  SAFE_UPDATE         {rel}")
    for rel in new_files:
        print(f"  NEW_FILE            {rel}")
    for sym_rel, tgt in symlink_actions:
        print(f"  NEW_SYMLINK         {sym_rel} -> {tgt}")
    for kind, rel in conflicts:
        print(f"  {kind:19s} {rel}")
    if stale:
        print("STALE_MANAGED_FILES:")
        for rel in stale:
            print(f"  {rel}")

old_cv = str(old_stamp.get("command_view") or "full")
new_cv = str(new_stamp.get("command_view") or "full")
if old_cv == "full" and new_cv == "slim" and any("/commands/" in rel for rel in stale):
    note = (
        "NOTE: stale command files remain on disk because command_view switched "
        "from full to slim (non-destructive); remove them manually if desired."
    )
    print(note, file=(sys.stderr if json_out else sys.stdout))

pack_new_files = []
backup_dir = None
if apply_mode:
    try:
        assert_no_symlink_rel(root, ".sdlc-install.json")
        for rel in updates + new_files:
            assert_no_symlink_rel(base_for(rel), rel)
        for kind, rel in conflicts:
            if kind != "SYMLINK_MISMATCH":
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
                if (root / ".git").exists():
                    print(f'REMINDER: move backup out of git tree when done: mv "{backup_dir}" "$TMPDIR/"')

        for rel in updates + new_files:
            src_p = staged_files[rel]
            safe_write_bytes(base_for(rel), rel, src_p.read_bytes(), stat.S_IMODE(src_p.stat().st_mode))

        for sym_rel, tgt in symlink_actions:
            sym_path = base_for(sym_rel) / sym_rel
            sym_path.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(tgt, str(sym_path))

        for kind, rel in conflicts:
            if kind == "SYMLINK_MISMATCH":
                continue
            pnew_rel = f"{rel}.pack-new"
            src_p = staged_files[rel]
            safe_write_bytes(base_for(rel), pnew_rel, src_p.read_bytes(), stat.S_IMODE(src_p.stat().st_mode))
            pack_new_files.append(pnew_rel)
            if not json_out:
                print(f"  WROTE_PACK_NEW      {pnew_rel}")

        updated_stamp = {
            "schema_version": 2,
            "pack_sha": new_stamp.get("pack_sha", "unknown"),
            "installed_at": new_stamp.get("installed_at"),
            "preset": new_stamp.get("preset", "") if preset_set else (str(old_stamp.get("preset") or "") or "legacy-v1"),
            "harness": new_stamp.get("harness"),
            "harnesses": new_stamp.get("harnesses", []),
            "profiles": new_stamp.get("profiles", []),
            "skill_tier": new_stamp.get("skill_tier"),
            "include_scripts": new_stamp.get("include_scripts", False),
            "include_checklists": new_stamp.get("include_checklists", False),
            "include_vendor": new_stamp.get("include_vendor", False),
            "include_hooks": new_stamp.get("include_hooks", False),
            "include_control_planes": new_stamp.get("include_control_planes", False),
            "include_skills": new_stamp.get("include_skills", True),
            "include_agents_md": new_stamp.get("include_agents_md", True),
            "claude_md": new_stamp.get("claude_md", "auto"),
            "command_view": new_stamp.get("command_view", "full"),
            "alias_count": new_stamp.get("alias_count", 56),
            "aliases_in_slim": new_stamp.get("aliases_in_slim", False),
            "antigravity_legacy_workflows": new_stamp.get("antigravity_legacy_workflows", False),
            "antigravity_agents": new_stamp.get("antigravity_agents", True),
            "antigravity_hide_vendored_slash": new_stamp.get("antigravity_hide_vendored_slash"),
            "include_legacy_commands": new_stamp.get("include_legacy_commands", False),
            "codex_openai_yaml": new_stamp.get("codex_openai_yaml", False),
            "link_skills": new_stamp.get("link_skills", False),
            "managed_symlinks": new_symlinks,
            "managed_hashes": dict(sorted(next_hashes.items())),
            "file_owners": new_stamp.get("file_owners", {}),
        }
        safe_write_bytes(root, ".sdlc-install.json", (json.dumps(updated_stamp, indent=2) + "\n").encode("utf-8"), 0o644)
    except (RuntimeError, OSError) as exc:
        sys.stderr.write(f"FAIL: {exc}\n")
        sys.exit(1)

if json_out:
    status = "conflicts" if conflicts else ("updates_available" if (not apply_mode and (updates or new_files or symlink_actions)) else "ok")
    print(json.dumps({
        "mode": "apply" if apply_mode else "check",
        "schema_version": 2,
        "status": status,
        "target": str(root),
        "updates": updates,
        "new_files": new_files,
        "new_symlinks": [{"path": s, "target": t} for s, t in symlink_actions],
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

parse_harnesses "$HARNESS"

case "$SKILL_TIER" in
  core|standard|full) ;;
  *) echo "Unknown skill tier: $SKILL_TIER (choose core|standard|full)" >&2; exit 2 ;;
esac

HAS_CLI=0
HAS_CLAUDE=0
HAS_OPENCODE=0
NEED_PY=0
EXPORT_PY=0
for h in $HARNESSES; do
  case "$h" in
    universal|dsh) NEED_PY=1; EXPORT_PY=1 ;;
    opencode)
      HAS_CLI=1; HAS_OPENCODE=1; NEED_PY=1; EXPORT_PY=1 ;;
    claude)
      HAS_CLI=1; HAS_CLAUDE=1; NEED_PY=1; EXPORT_PY=1 ;;
    *)
      HAS_CLI=1; NEED_PY=1; EXPORT_PY=1 ;;
  esac
done
# Mixed opencode + other harness uses exporter for unified flat dedupe.
if [ "$HAS_OPENCODE" -eq 1 ] && [ "$EXPORT_PY" -eq 1 ]; then
  NEED_PY=1
fi
if [ "$NEED_PY" -eq 1 ]; then
  command -v python3 >/dev/null 2>&1 || { echo "FAIL: python3 required for harness export" >&2; exit 1; }
  python3 -c 'import yaml' 2>/dev/null || { echo "FAIL: PyYAML required for harness export" >&2; exit 1; }
fi

if [ "$LINK_SKILLS" -eq 1 ]; then
  command -v python3 >/dev/null 2>&1 || { echo "FAIL: python3 required for --link-skills" >&2; exit 1; }
  if ! python3 -c 'import os,sys; sys.exit(0 if os.name=="posix" and sys.platform!="win32" and hasattr(os,"symlink") else 1)'; then
    echo "FAIL: --link-skills is supported only on POSIX platforms with symlink support" >&2
    exit 2
  fi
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

managed_for() {
  case "$1" in
    universal|dsh)
      echo ".agents/skills"; echo ".agents/rules" ;;
    opencode)
      echo ".agents/skills"; echo ".agents/rules"; echo ".opencode/commands"; echo ".opencode/agents" ;;
    claude)
      echo ".claude"
      if [ "$CLAUDE_MD" != "off" ]; then echo "CLAUDE.md"; fi
      if [ "$LINK_SKILLS" -eq 1 ]; then echo ".agents/skills"; fi ;;
    codex)
      echo ".codex"; echo ".agents/skills" ;;
    antigravity)
      echo ".agents/rules"; echo ".agents/skills"
      if [ "$ANTIGRAVITY_AGENTS" -eq 1 ]; then echo ".agents/agents"; fi
      if [ "$ANTIGRAVITY_LEGACY_WORKFLOWS" -eq 1 ]; then echo ".agents/workflows"; fi ;;
    cursor)
      echo ".cursor" ;;
    copilot)
      echo ".github/prompts"; echo ".github/skills"; echo ".github/copilot-instructions.md" ;;
    gemini)
      echo ".gemini"; echo "GEMINI.md"; echo ".agents/skills" ;;
    windsurf)
      echo ".windsurf"; echo ".agents/skills" ;;
    *)
      if command -v python3 >/dev/null 2>&1 && [ -f "$SRC/data/harnesses.json" ]; then
        python3 - "$SRC/data/harnesses.json" "$1" <<'PY'
import json, sys
d = json.load(open(sys.argv[1], encoding="utf-8"))
info = (d.get("first_class") or {}).get(sys.argv[2]) or (d.get("additional") or {}).get(sys.argv[2]) or {}
for k in ("skills_dir", "commands_dir"):
    if info.get(k):
        print(info[k])
PY
      fi ;;
  esac
}

MANAGED=""
if [ "$HAS_CLI" -eq 1 ]; then
  MANAGED=".opencode/skills"
fi
for h in $HARNESSES; do
  for p in $(managed_for "$h"); do
    case " $MANAGED " in *" $p "*) ;; *) MANAGED="$MANAGED $p" ;; esac
  done
done
MANAGED="$(echo "$MANAGED" | sed 's/^ *//; s/ *$//')"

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
echo "INSTALL_PLAN: preset=${PRESET_DISPLAY:-custom} harness=$HARNESS_CSV skills=$([ "$NO_SKILLS" -eq 1 ] && echo off || echo on) skill_tier=$SKILL_TIER command_view=$COMMAND_VIEW claude_md=$CLAUDE_MD link_skills=$([ "$LINK_SKILLS" -eq 1 ] && echo on || echo off) rules=$SRC_RULES_COUNT commands=$((SRC_CUSTOM_CMDS_COUNT + SRC_UPSTREAM_CMDS_COUNT)) agents=$SRC_AGENTS_COUNT profiles=${PROFILE_DISPLAY:-none}"
echo "  managed paths: $MANAGED"
if [ "$NEED_PY" -eq 1 ]; then
  echo "  adapters -> generated by scripts/export_harnesses.py (flat into target)"
fi
if [ "$NO_AGENTS_MD" -eq 0 ]; then echo "  AGENTS.md     -> $AGENTS_MD_DST"; fi
if [ "$INCLUDE_VENDOR" -eq 1 ]; then
  echo "  vendor/       -> $VENDOR_DST (full archive; vendor/automations/pstack/ stays dormant)"
elif [ "$HAS_CLI" -eq 1 ]; then
  echo "  vendor/       -> $VENDOR_DST/agents/egm (6 EGM personas only; full vendor/ omitted via --no-vendor)"
fi
if [ "$INCLUDE_SCRIPTS" -eq 1 ]; then echo "  scripts/      -> $ROOT_DIR/scripts (6 runtime helpers incl. handoff.py)"; fi
if [ "$INCLUDE_CHECKLISTS" -eq 1 ]; then
  CHECKLIST_CSV="$(echo "$CHECKLIST_FILES" | tr ' ' ',' | sed 's/,/, /g')"
  echo "  checklists/   -> $ROOT_DIR ($CHECKLIST_CSV)"
fi
if [ "$INCLUDE_HOOKS" -eq 1 ]; then echo "  .githooks/    -> $ROOT_DIR/.githooks (templates only; opt-in activation)"; fi
if [ "$INCLUDE_CONTROL_PLANES" -eq 1 ]; then echo "  docs/         -> $ROOT_DIR/docs/CONTROL_PLANES.md"; fi
if [ "$HARNESS_CSV" = "all" ] && [ "$LINK_SKILLS" -eq 0 ] && [ "$NO_SKILLS" -eq 0 ]; then
  echo "  NOTE: --harness all mirrors skills into .claude/skills/ (pass --link-skills on POSIX to symlink instead)"
fi
case " $HARNESSES " in *" antigravity "*)
  if [ "$SKILL_TIER" = "full" ]; then
    echo "  WARN: --harness antigravity with --skill-tier full loads 113 vendored + 63 entry skills (disable-slash-command: true hides / menu clutter only, not preload tokens). Recommend --skill-tier core or standard to stay under the 20,000-token budget." >&2
  fi
  if [ "$ANTIGRAVITY_HIDE_VENDORED_SLASH" = "on" ]; then
    case " $HARNESSES " in *" opencode "*|*" codex "*|*" windsurf "*|*" gemini "*|*" dsh "*|*" universal "*)
      echo "  WARN: --antigravity-hide-vendored-slash mutates shared .agents/skills/ SKILL.md copies for co-installed harnesses." >&2 ;;
    esac
  fi ;;
esac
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
    .github/skills) echo "github/skills" ;;
    *) echo "$1" | tr './' '--' | sed 's/^-//' ;;
  esac
}

EXTRA_PATHS=""
if [ "$NO_AGENTS_MD" -eq 0 ]; then EXTRA_PATHS="$EXTRA_PATHS AGENTS.md"; fi
if [ "$INCLUDE_VENDOR" -eq 1 ]; then
  EXTRA_PATHS="$EXTRA_PATHS vendor"
elif [ "$HAS_CLI" -eq 1 ]; then
  for f in codebase_details.md comprehension.md design_critic.md inventive_catalyst.md synthesizer.md zoom_out.md; do
    EXTRA_PATHS="$EXTRA_PATHS vendor/agents/egm/$f"
  done
fi
if [ "$INCLUDE_SCRIPTS" -eq 1 ]; then
  for f in $SCRIPT_FILES; do
    EXTRA_PATHS="$EXTRA_PATHS scripts/$f"
  done
fi
if [ "$INCLUDE_CHECKLISTS" -eq 1 ]; then
  EXTRA_PATHS="$EXTRA_PATHS $CHECKLIST_FILES"
fi
if [ "$INCLUDE_HOOKS" -eq 1 ]; then
  EXTRA_PATHS="$EXTRA_PATHS $HOOK_FILES"
fi
if [ "$INCLUDE_CONTROL_PLANES" -eq 1 ]; then
  EXTRA_PATHS="$EXTRA_PATHS docs/CONTROL_PLANES.md"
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
      mkdir -p "$(dirname "$BACKUP/$(backup_label "$p")")"
      cp -R "$d" "$BACKUP/$(backup_label "$p")" && rm -rf "$d"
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
  if [ -e "$ROOT_DIR/.git" ]; then
    echo "REMINDER: move backup out of git tree when done: mv \"$BACKUP\" \"\$TMPDIR/\""
  fi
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

if [ "$EXPORT_PY" -eq 0 ] && [ "$HAS_OPENCODE" -eq 1 ]; then
  if [ "$NO_SKILLS" -eq 0 ]; then
    copy_skills_tier "$SKILLS_DST"
  fi
  mkdir -p "$RULES_DST" "$CMDS_DST" "$AGENTS_DST"
  cp -R "$SRC/.agents/rules/." "$RULES_DST/"
  if [ "$COMMAND_VIEW" = "slim" ]; then
    for cmd_stem in sdlc sdlc-fast sdlc-full sdlc-tutor; do
      [ -f "$SRC/.opencode/commands/$cmd_stem.md" ] && cp -R "$SRC/.opencode/commands/$cmd_stem.md" "$CMDS_DST/"
    done
  else
    set -- "$SRC/.opencode/commands"/sdlc*.md
    if [ -e "$1" ]; then cp -R "$@" "$CMDS_DST/"; fi
    cp -R "$SRC/.opencode/commands/addyosmani" "$CMDS_DST/"
  fi
  cp -R "$SRC/.opencode/agents"/sdlc-*.md "$SRC/.opencode/agents"/egm-*.md "$AGENTS_DST/"
  mkdir -p "$OWN_SKILLS_DST"
  cp -R "$SRC/.opencode/skills/." "$OWN_SKILLS_DST/"
elif [ "$EXPORT_PY" -eq 1 ]; then
  EXPORT_SKILLS=""
  [ "$NO_SKILLS" -eq 1 ] || EXPORT_SKILLS="--include-skills"
  SKIP_AGENTS_MD=""
  [ "$NO_AGENTS_MD" -eq 1 ] && SKIP_AGENTS_MD="--skip-agents-md" || true
  TIER_ARGS="--skill-tier $SKILL_TIER --claude-md $CLAUDE_MD --command-view $COMMAND_VIEW"
  [ "$ALIASES_IN_SLIM" -eq 1 ] && TIER_ARGS="$TIER_ARGS --aliases-in-slim" || true
  [ "$ANTIGRAVITY_LEGACY_WORKFLOWS" -eq 1 ] && TIER_ARGS="$TIER_ARGS --antigravity-legacy-workflows" || true
  [ "$ANTIGRAVITY_AGENTS" -eq 0 ] && TIER_ARGS="$TIER_ARGS --no-antigravity-agents" || true
  [ "$ANTIGRAVITY_HIDE_VENDORED_SLASH" = "on" ] && TIER_ARGS="$TIER_ARGS --antigravity-hide-vendored-slash" || true
  [ "$ANTIGRAVITY_HIDE_VENDORED_SLASH" = "off" ] && TIER_ARGS="$TIER_ARGS --no-antigravity-hide-vendored-slash" || true
  [ "$INCLUDE_LEGACY_COMMANDS" -eq 1 ] && TIER_ARGS="$TIER_ARGS --include-legacy-commands" || true
  [ "$CODEX_OPENAI_YAML" -eq 1 ] && TIER_ARGS="$TIER_ARGS --codex-openai-yaml" || true
  [ "$LINK_SKILLS" -eq 1 ] && [ "$HAS_CLAUDE" -eq 1 ] && TIER_ARGS="$TIER_ARGS --link-skills" || true
  [ -n "$PROFILE_DISPLAY" ] && TIER_ARGS="$TIER_ARGS --profile $PROFILE_DISPLAY" || true
  python3 "$SRC/scripts/export_harnesses.py" --harness "$HARNESS_CSV" --flat --out "$ROOT_DIR" $EXPORT_SKILLS $SKIP_AGENTS_MD $TIER_ARGS
fi

# Opt-in POSIX symlink: .claude/skills -> ../.agents/skills (no duplicate copy).
LINK_SKILLS_ACTIVE=0
if [ "$LINK_SKILLS" -eq 1 ] && [ "$HAS_CLAUDE" -eq 1 ]; then
  CLAUDE_SKILLS_DST="$(root_of .claude/skills)"
  case " $HARNESSES " in *" antigravity "*)
    if [ "$ANTIGRAVITY_HIDE_VENDORED_SLASH" = "on" ]; then
      echo "  WARN: --link-skills with antigravity + --antigravity-hide-vendored-slash exposes disable-slash-command: true to Claude." >&2
    fi ;;
  esac
  if [ ! -d "$SKILLS_DST" ] && [ -d "$CLAUDE_SKILLS_DST" ] && [ ! -L "$CLAUDE_SKILLS_DST" ]; then
    mkdir -p "$(dirname "$SKILLS_DST")"
    mv "$CLAUDE_SKILLS_DST" "$SKILLS_DST"
  elif [ -d "$CLAUDE_SKILLS_DST" ] && [ ! -L "$CLAUDE_SKILLS_DST" ]; then
    rm -rf "$CLAUDE_SKILLS_DST"
  fi
  if [ -d "$SKILLS_DST" ]; then
    mkdir -p "$(dirname "$CLAUDE_SKILLS_DST")"
    ln -s "../.agents/skills" "$CLAUDE_SKILLS_DST"
    LINK_SKILLS_ACTIVE=1
  fi
fi

if [ "$NO_AGENTS_MD" -eq 0 ]; then cp -R "$SRC/AGENTS.md" "$AGENTS_MD_DST"; fi
if [ "$INCLUDE_VENDOR" -eq 1 ]; then
  cp -R "$SRC/vendor" "$VENDOR_DST"
elif [ "$HAS_CLI" -eq 1 ]; then
  mkdir -p "$VENDOR_DST/agents/egm"
  for f in codebase_details.md comprehension.md design_critic.md inventive_catalyst.md synthesizer.md zoom_out.md; do
    cp -R "$SRC/vendor/agents/egm/$f" "$VENDOR_DST/agents/egm/$f"
  done
fi
if [ "$INCLUDE_SCRIPTS" -eq 1 ]; then
  mkdir -p "$ROOT_DIR/scripts"
  for f in $SCRIPT_FILES; do
    cp -R "$SRC/scripts/$f" "$ROOT_DIR/scripts/$f"
  done
fi
if [ "$INCLUDE_CHECKLISTS" -eq 1 ]; then
  for f in $CHECKLIST_FILES; do
    mkdir -p "$ROOT_DIR/$(dirname "$f")"
    cp -R "$SRC/$f" "$ROOT_DIR/$f"
  done
fi
if [ "$INCLUDE_HOOKS" -eq 1 ]; then
  mkdir -p "$ROOT_DIR/.githooks"
  for f in $HOOK_FILES; do
    cp "$SRC/$f" "$ROOT_DIR/$f"
    chmod 0755 "$ROOT_DIR/$f"
  done
fi
if [ "$INCLUDE_CONTROL_PLANES" -eq 1 ]; then
  mkdir -p "$ROOT_DIR/docs"
  cp "$SRC/docs/CONTROL_PLANES.md" "$ROOT_DIR/docs/CONTROL_PLANES.md"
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

# Opt-in .git/info/exclude update (never touches .gitignore).
if [ "$LOCAL_EXCLUDE" -eq 1 ] && [ "$GLOBAL_MODE" -eq 0 ]; then
  if git -C "$ROOT_DIR" rev-parse --git-dir >/dev/null 2>&1; then
    EXCL_PATH="$(git -C "$ROOT_DIR" rev-parse --git-path info/exclude)"
    case "$EXCL_PATH" in
      /*) ;;
      *) EXCL_PATH="$ROOT_DIR/$EXCL_PATH" ;;
    esac
    mkdir -p "$(dirname "$EXCL_PATH")"
    [ -f "$EXCL_PATH" ] || : > "$EXCL_PATH"
    EXCL_ENTRIES=".sdlc-install.json .sdlc-state/"
    for h in $HARNESSES; do
      for mp in $(managed_for "$h"); do
        case "$mp" in
          .agents/*) case " $EXCL_ENTRIES " in *" .agents/ "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES .agents/" ;; esac ;;
          .opencode/*) case " $EXCL_ENTRIES " in *" .opencode/ "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES .opencode/" ;; esac ;;
          .claude) case " $EXCL_ENTRIES " in *" .claude/ "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES .claude/" ;; esac ;;
          .codex) case " $EXCL_ENTRIES " in *" .codex/ "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES .codex/" ;; esac ;;
          .cursor) case " $EXCL_ENTRIES " in *" .cursor/ "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES .cursor/" ;; esac ;;
          .gemini) case " $EXCL_ENTRIES " in *" .gemini/ "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES .gemini/" ;; esac ;;
          .windsurf) case " $EXCL_ENTRIES " in *" .windsurf/ "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES .windsurf/" ;; esac ;;
          .github/*) case " $EXCL_ENTRIES " in *" $mp "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES $mp" ;; esac ;;
          CLAUDE.md|GEMINI.md) case " $EXCL_ENTRIES " in *" $mp "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES $mp" ;; esac ;;
        esac
      done
    done
    [ "$HAS_CLI" -eq 1 ] && case " $EXCL_ENTRIES " in *" .opencode/ "*) ;; *) EXCL_ENTRIES="$EXCL_ENTRIES .opencode/" ;; esac
    for entry in $EXCL_ENTRIES; do
      if ! grep -Fxq "$entry" "$EXCL_PATH" 2>/dev/null; then
        printf '%s\n' "$entry" >> "$EXCL_PATH"
      fi
    done
    echo "LOCAL_EXCLUDE: updated $EXCL_PATH"
  else
    echo "WARN: --local-exclude skipped (target is not a git repository)" >&2
  fi
fi

# Write .sdlc-install.json v2 stamp with file_owners and managed_symlinks.
if command -v python3 >/dev/null 2>&1; then
  PACK_SHA="$(git -C "$SRC" rev-parse HEAD 2>/dev/null || echo unknown)"
  python3 - "$ROOT_DIR" "$PACK_SHA" "$PRESET" "$HARNESS_CSV" "$HARNESSES" "$SKILL_TIER" \
    "$INCLUDE_SCRIPTS" "$INCLUDE_CHECKLISTS" "$INCLUDE_VENDOR" "$INCLUDE_HOOKS" "$INCLUDE_CONTROL_PLANES" \
    "$NO_AGENTS_MD" "$NO_SKILLS" "$CLAUDE_MD" "$LINK_SKILLS_ACTIVE" "$PROFILE_DISPLAY" \
    "$GLOBAL_MODE" "$HOME" "$SCRIPT_FILES" "$CHECKLIST_FILES" "$HOOK_FILES" "$HAS_CLI" "$COMMAND_VIEW" \
    "$ALIASES_IN_SLIM" "$ANTIGRAVITY_LEGACY_WORKFLOWS" "$ANTIGRAVITY_AGENTS" "$ANTIGRAVITY_HIDE_VENDORED_SLASH" \
    "$INCLUDE_LEGACY_COMMANDS" "$CODEX_OPENAI_YAML" "$SRC/data/harnesses.json" <<'PY'
import datetime, hashlib, json, os, sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
pack_sha, preset, harness_csv = sys.argv[2], sys.argv[3], sys.argv[4]
harnesses = sys.argv[5].split()
skill_tier = sys.argv[6]
inc_scripts = sys.argv[7] == "1"
inc_checklists = sys.argv[8] == "1"
inc_vendor = sys.argv[9] == "1"
inc_hooks = sys.argv[10] == "1"
inc_cp = sys.argv[11] == "1"
no_agents_md = sys.argv[12] == "1"
no_skills = sys.argv[13] == "1"
claude_md = sys.argv[14]
link_skills_active = sys.argv[15] == "1"
profiles = [p for p in sys.argv[16].split(",") if p]
global_mode = sys.argv[17] == "1"
home = Path(sys.argv[18]).resolve()
script_files = sys.argv[19].split()
checklist_files = sys.argv[20].split()
hook_files = sys.argv[21].split()
has_cli = sys.argv[22] == "1"
command_view = sys.argv[23]
aliases_in_slim = sys.argv[24] == "1"
ag_legacy_wf = sys.argv[25] == "1"
ag_agents = sys.argv[26] == "1"
ag_hide_slash_raw = sys.argv[27]
inc_legacy_cmds = sys.argv[28] == "1"
codex_yaml = sys.argv[29] == "1"
harnesses_json_path = Path(sys.argv[30])
harnesses_reg = json.loads(harnesses_json_path.read_text(encoding="utf-8")) if harnesses_json_path.is_file() else {}
all_reg = {**(harnesses_reg.get("first_class") or {}), **(harnesses_reg.get("additional") or {})}
_ag_shared_writers = [
    h for h in harnesses
    if ((all_reg.get(h) or {}).get("skills_dir") == ".agents/skills")
    or (h == "claude" and link_skills_active)
]
if ag_hide_slash_raw == "on":
    ag_hide_slash = "antigravity" in harnesses
elif ag_hide_slash_raw == "off":
    ag_hide_slash = False
else:
    ag_hide_slash = ("antigravity" in harnesses) and (len(_ag_shared_writers) == 1)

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

managed_hashes = {}
file_owners = {}
managed_symlinks = {}
if link_skills_active:
    managed_symlinks[".claude/skills"] = "../.agents/skills"

def record(rel, owner, is_extra=False):
    base = base_for(rel, is_extra)
    p = base / rel
    if not p.exists() or p.is_symlink():
        return
    if p.is_dir():
        files = []
        for f in sorted(p.rglob("*")):
            if f.is_symlink() or not f.is_file():
                continue
            # Never walk through declared symlink children.
            rkey = f.relative_to(base).as_posix()
            if any(rkey == s or rkey.startswith(s + "/") for s in managed_symlinks):
                continue
            files.append(f)
    else:
        files = [p]
    for f in files:
        key = f.relative_to(base).as_posix()
        if key not in managed_hashes:
            managed_hashes[key] = hashlib.sha256(f.read_bytes()).hexdigest()
        owners = file_owners.setdefault(key, [])
        if owner not in owners:
            owners.append(owner)

def paths_for_harness(h):
    if h in ("universal", "dsh"):
        return [".agents/rules", ".agents/skills"]
    if h == "opencode":
        return [".agents/rules", ".opencode/commands", ".opencode/agents", ".agents/skills"]
    if h == "claude":
        res = [".claude"]
        if claude_md != "off":
            res.append("CLAUDE.md")
        if link_skills_active:
            res.append(".agents/skills")
        return res
    if h == "codex":
        return [".codex", ".agents/skills"]
    if h == "antigravity":
        res = [".agents/rules", ".agents/skills"]
        if ag_agents:
            res.append(".agents/agents")
        if ag_legacy_wf:
            res.append(".agents/workflows")
        return res
    if h == "cursor":
        return [".cursor"]
    if h == "copilot":
        return [".github/prompts", ".github/skills", ".github/copilot-instructions.md"]
    if h == "gemini":
        return [".gemini", "GEMINI.md", ".agents/skills"]
    if h == "windsurf":
        return [".windsurf", ".agents/skills"]
    info = all_reg.get(h) or {}
    return [info[k] for k in ("skills_dir", "commands_dir") if info.get(k)]

for h in harnesses:
    for rel in paths_for_harness(h):
        record(rel, h, False)
if has_cli:
    record(".opencode/skills", "core", False)
if profiles:
    record(".sdlc-profile.json", "profile", False)
    record("docs/profile.md", "profile", False)
    if "android" in profiles:
        record("docs/profiles/android.md", "profile", False)
if not no_agents_md:
    record("AGENTS.md", "core", True)
if inc_vendor:
    record("vendor", "vendor", True)
elif has_cli:
    record("vendor/agents/egm", "core", True)
if inc_scripts:
    for f in script_files:
        record(f"scripts/{f}", "scripts", True)
if inc_checklists:
    for f in checklist_files:
        record(f, "checklists", True)
if inc_hooks:
    for f in hook_files:
        record(f, "hooks", True)
if inc_cp:
    record("docs/CONTROL_PLANES.md", "core", True)

for k in file_owners:
    file_owners[k].sort()

stamp = {
    "schema_version": 2,
    "pack_sha": pack_sha,
    "installed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    "preset": preset,
    "harness": harness_csv,
    "harnesses": harnesses,
    "profiles": profiles,
    "skill_tier": skill_tier,
    "include_scripts": inc_scripts,
    "include_checklists": inc_checklists,
    "include_vendor": inc_vendor,
    "include_hooks": inc_hooks,
    "include_control_planes": inc_cp,
    "include_skills": not no_skills,
    "include_agents_md": not no_agents_md,
    "claude_md": claude_md,
    "command_view": command_view,
    "alias_count": 56,
    "aliases_in_slim": aliases_in_slim,
    "antigravity_legacy_workflows": ag_legacy_wf,
    "antigravity_agents": ag_agents,
    "antigravity_hide_vendored_slash": ag_hide_slash,
    "include_legacy_commands": inc_legacy_cmds,
    "codex_openai_yaml": codex_yaml,
    "link_skills": link_skills_active,
    "managed_symlinks": dict(sorted(managed_symlinks.items())),
    "managed_hashes": dict(sorted(managed_hashes.items())),
    "file_owners": dict(sorted(file_owners.items())),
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

# Restore non-colliding foreign skills after writing stamp so they stay unmanaged (0 upgrade drift).
if [ "$FORCE" -eq 1 ]; then
  for _pair in "agents-skills:.agents/skills" "claude/skills:.claude/skills" "cursor/skills:.cursor/skills" "github/skills:.github/skills"; do
    _bsub="${_pair%%:*}"
    _drel="${_pair#*:}"
    _bd="$BACKUP/$_bsub"
    _dd="$(root_of "$_drel")"
    if [ -L "$_dd" ]; then
      continue
    fi
    if [ -d "$_bd" ] && [ -d "$_dd" ]; then
      RESTORED_FOREIGN=""
      for fd in "$_bd"/*; do
        [ -d "$fd" ] || continue
        [ -L "$fd" ] && continue
        fname="$(basename "$fd")"
        if [ ! -e "$_dd/$fname" ] && [ ! -L "$_dd/$fname" ]; then
          cp -R "$fd" "$_dd/$fname"
          RESTORED_FOREIGN="$RESTORED_FOREIGN $fname"
        fi
      done
      if [ -n "$RESTORED_FOREIGN" ]; then
        echo "WARN: preserved foreign skill(s) in $_drel/ (backup kept):$RESTORED_FOREIGN" >&2
      fi
    fi
  done
fi

echo "HARNESS SUMMARY (target: $ROOT_DIR; preset=${PRESET_DISPLAY:-custom}; counts are files)"
for h in $HARNESSES; do
  total=0
  layers=""
  for p in $(managed_for "$h"); do
    d="$(root_of "$p")"
    if [ -L "$d" ]; then
      layers="$layers $p->$(readlink "$d")"
      continue
    elif [ -d "$d" ]; then n="$(find "$d" -type f | wc -l | tr -d ' ')"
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
echo "POST-INSTALL NOTES:"
if [ "$INCLUDE_HOOKS" -eq 1 ]; then
  echo "  - Opt-in Git hooks copied to .githooks/ (NOT activated). Enable with: git config core.hooksPath .githooks"
fi
if [ "$INCLUDE_VENDOR" -eq 1 ]; then
  echo "  - vendor/automations/pstack/ is archived as DORMANT and never auto-wired."
fi
echo "  - Commit the install as its own baseline commit: git add -A && git commit -m \"chore: install ai-sdlc-workflow-pack baseline\""
echo "  - Keep prove_run.py --receipt outside the repo (e.g., \"\$TMPDIR/test-receipt.json\") so it does not mark itself stale."
