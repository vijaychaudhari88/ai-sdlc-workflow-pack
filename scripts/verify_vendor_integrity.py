#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Verify vendored originals match VENDOR_MANIFEST.json byte-for-byte."""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "VENDOR_MANIFEST.json"
WATCH = [ROOT / ".agents", ROOT / "vendor", ROOT / ".opencode"]


def canonical_sha(path):
    p = Path(path)
    h = hashlib.sha256()
    if p.is_file():
        return hashlib.sha256(p.read_bytes()).hexdigest()
    files = sorted(z for z in p.rglob("*") if z.is_file())
    for x in files:
        data = x.read_bytes()
        h.update(x.relative_to(p).as_posix().encode() + b"\0" + str(len(data)).encode() + b"\0" + data)
    return h.hexdigest()


def main():
    errors = []
    if not MANIFEST.exists():
        print("FAIL: VENDOR_MANIFEST.json missing")
        return 1
    data = json.loads(MANIFEST.read_text())
    entries = data.get("entries", [])
    checks = 0
    manifested_skill_dirs = set()
    for entry in entries:
        for rel in entry.get("dest_paths", []):
            dest = ROOT / rel
            checks += 1
            if rel.startswith(".agents/skills/") and "/" not in rel[len(".agents/skills/"):]:
                manifested_skill_dirs.add(Path(rel).name)
            if not dest.exists():
                errors.append(f"missing dest: {rel}")
                continue
            actual = canonical_sha(dest)
            if actual != entry.get("sha256"):
                errors.append(f"sha256 drift: {rel}")
    for base in WATCH:
        if not base.exists():
            continue
        for p in [base, *base.rglob("*")]:
            if p.is_symlink():
                errors.append(f"symlink found: {p.relative_to(ROOT)}")
    skills_root = ROOT / ".agents/skills"
    if skills_root.exists():
        for d in sorted(skills_root.iterdir()):
            if d.is_dir() and (d / "SKILL.md").is_file() and d.name not in manifested_skill_dirs:
                errors.append(f"unmanifested skill folder: .agents/skills/{d.name}")
    print(f"VENDOR_INTEGRITY: checked={checks} entries={len(entries)} errors={len(errors)}")
    for e in errors[:50]:
        print("  FAIL:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
