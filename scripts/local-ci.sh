#!/bin/sh
# Local-first CI: deterministic checks, zero secrets, zero global installs.
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT" || exit 1
PY=python3
FAILED=0
run() {
  name="$1"; shift
  out="$("$@" 2>&1)"; status=$?
  if [ "$status" -eq 0 ]; then
    printf 'PASS  %s\n' "$name"
  else
    printf 'FAIL  %s\n' "$name"
    printf '%s\n' "$out" | sed 's/^/      /'
    FAILED=1
  fi
}
echo "=== local-ci.sh: ai-sdlc-workflow-pack ==="
run "verify_vendor_integrity.py" "$PY" scripts/verify_vendor_integrity.py
run "validate_skills.py" "$PY" scripts/validate_skills.py
run "validate_evals.py" "$PY" scripts/validate_evals.py
run "check_verify_drift.py" "$PY" scripts/check_verify_drift.py
run "check_upstream_updates.py --offline" "$PY" scripts/check_upstream_updates.py --offline
run "sync_vendor.py --self-test" "$PY" scripts/sync_vendor.py --self-test
run "check_careful.py --self-test" "$PY" scripts/check_careful.py --self-test
run "check_protected_diff.py --self-test" "$PY" scripts/check_protected_diff.py --self-test
run "handoff.py --self-test" "$PY" scripts/handoff.py --self-test
run "export_harnesses.py --self-test" "$PY" scripts/export_harnesses.py --self-test
if [ -n "$(ls .github/workflows/*.y*ml 2>/dev/null | head -n 1)" ]; then
  run "check_action_pins.py" "$PY" scripts/check_action_pins.py
else
  printf 'SKIP  check_action_pins.py (no workflows yet)\n'
fi
run "json_yaml_foundation" "$PY" -c '
import json,yaml
json.load(open("VENDOR_MANIFEST.json"))
json.load(open("templates/feature_list.json"))
for p in [".github/ISSUE_TEMPLATE/feature_request.yml",".github/ISSUE_TEMPLATE/bug_report.yml"]:
    yaml.safe_load(open(p))
print("JSON/YAML foundation ok")
'
if [ "$FAILED" -ne 0 ]; then
  echo "=== local-ci.sh: FAIL ==="
  exit 1
fi
echo "=== local-ci.sh: ALL CHECKS PASS ==="
