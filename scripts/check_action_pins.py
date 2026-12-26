#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Audit GitHub Actions workflows for SHA pinning and least privilege."""
import argparse
import glob
import re
import sys
from pathlib import Path

import yaml

SHA40 = re.compile(r"@[0-9a-fA-F]{40}$")
HEAD_REF = re.compile(r"github\.event\.pull_request\.head\.(sha|ref)")


def norm_keys(obj):
    if isinstance(obj, dict):
        return {(str(k) if k is not True else "on"): norm_keys(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [norm_keys(v) for v in obj]
    return obj


def check_permissions(perms, scope, issues):
    if perms is None:
        issues.append(f"{scope}: missing top-level permissions")
        return
    if isinstance(perms, str):
        if perms == "write-all":
            issues.append(f"{scope}: permissions: write-all")
        return
    if not isinstance(perms, dict):
        issues.append(f"{scope}: invalid permissions shape")
        return
    for key, val in perms.items():
        if val == "write-all" or val == "*":
            issues.append(f"{scope}: overly broad permission {key}: {val}")
        elif val == "write":
            if scope == "workflow":
                issues.append(f"workflow: overly broad top-level write permission {key}: {val}")
            elif key in {"contents", "packages", "actions"}:
                issues.append(f"{scope}: broad write permission {key}: {val}")


def check_file(path):
    raw = Path(path).read_text(encoding="utf-8", errors="replace")
    try:
        doc = norm_keys(yaml.safe_load(raw)) or {}
    except Exception as exc:
        return [f"{path}: YAML parse error: {exc}"]
    issues = []
    check_permissions(doc.get("permissions"), "workflow", issues)
    uses = re.findall(r"^\s*(?:-\s*)?uses:\s*([^\s#]+)", raw, re.M)
    for u in uses:
        if u.startswith("./"):
            continue
        if not SHA40.search(u):
            issues.append(f"{path}: unpinned action uses: {u}")
    if "allowed_non_write_users" in raw and re.search(r'allowed_non_write_users:\s*["\']?\*', raw):
        issues.append(f"{path}: allowed_non_write_users: '*'")
    events = doc.get("on")
    event_names = []
    if isinstance(events, str):
        event_names = [events]
    elif isinstance(events, dict):
        event_names = list(events.keys())
    elif isinstance(events, list):
        event_names = [str(e) for e in events]
    if "pull_request_target" in event_names and HEAD_REF.search(raw):
        issues.append(f"{path}: pull_request_target with PR head checkout")
    elif "workflow_run" in event_names and HEAD_REF.search(raw):
        issues.append(f"{path}: workflow_run with PR head checkout")
    elif HEAD_REF.search(raw):
        issues.append(f"{path}: PR head ref checkout")
    for jname, job in (doc.get("jobs") or {}).items():
        if isinstance(job, dict) and "permissions" in job:
            check_permissions(job.get("permissions"), f"job:{jname}", issues)
    return issues


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--path", help="single workflow file to check")
    args = ap.parse_args()
    files = [args.path] if args.path else sorted(
        glob.glob(".github/workflows/*.yml") + glob.glob(".github/workflows/*.yaml")
    )
    issues = []
    for f in files:
        issues.extend(check_file(f))
    print(f"ACTION_PINS: files={len(files)} issues={len(issues)}")
    for i in issues:
        print("  FAIL:", i)
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
