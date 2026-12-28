#!/usr/bin/env python3
"""Read-only target repo inspector for agent-first ai-sdlc-workflow-pack installs."""
import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS_MARKERS = {
    "opencode": (".opencode", "opencode.json", "opencode.jsonc"),
    "claude": (".claude", "CLAUDE.md"),
    "codex": (".codex",),
    "antigravity": (".agents/workflows",),
    "cursor": (".cursor",),
    "copilot": (".github/prompts", ".github/copilot-instructions.md"),
    "gemini": (".gemini", "GEMINI.md"),
    "windsurf": (".windsurf",),
}

MANIFEST_PROFILES = (
    ("build.gradle.kts", "android"),
    ("build.gradle", "android"),
    ("AndroidManifest.xml", "android"),
    ("Package.swift", "ios"),
    ("package.json", "web"),
    ("pyproject.toml", "backend-api"),
    ("requirements.txt", "backend-api"),
    ("go.mod", "backend-api"),
    ("Cargo.toml", "cli-scripts"),
)

COLLISION_PATHS = (
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".github/copilot-instructions.md",
    ".agents/skills",
    ".claude/skills",
    ".opencode/skills",
    "skills-lock.json",
    ".sdlc-install.json",
    ".sdlc-profile.json",
)


def git_info(target):
    try:
        top = subprocess.run(
            ["git", "-C", str(target), "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, check=False,
        )
    except FileNotFoundError:
        return "not-git", None
    if top.returncode != 0:
        return "not-git", None
    git_root = str(Path(top.stdout.strip()).resolve())
    head = subprocess.run(
        ["git", "-C", str(target), "rev-parse", "--verify", "HEAD"],
        capture_output=True, text=True, check=False,
    )
    if head.returncode != 0:
        return "zero-commit", git_root
    status = subprocess.run(
        ["git", "-C", str(target), "status", "--porcelain"],
        capture_output=True, text=True, check=False,
    )
    state = "dirty" if status.stdout.strip() else "clean"
    return state, git_root


def detect_harnesses(target):
    found = []
    for name, markers in HARNESS_MARKERS.items():
        if any((target / m).exists() or (target / m).is_symlink() for m in markers):
            found.append(name)
    return found


def detect_profiles(target):
    found = []
    seen = set()
    # Depth <= 2 relative to target (target/*/*), ignoring hidden/build dirs.
    skip = {".git", "node_modules", ".venv", "venv", "dist", "build", "target", ".next"}
    candidates = [target]
    try:
        for child in sorted(target.iterdir()):
            if child.name in skip or child.name.startswith(".") or not child.is_dir() or child.is_symlink():
                continue
            candidates.append(child)
            for grand in sorted(child.iterdir()):
                if grand.name in skip or grand.name.startswith(".") or not grand.is_dir() or grand.is_symlink():
                    continue
                candidates.append(grand)
    except OSError:
        pass

    for d in candidates:
        for fname, prof in MANIFEST_PROFILES:
            if (d / fname).is_file() and prof not in seen:
                seen.add(prof)
                found.append(prof)
        if any(d.glob("*.csproj")) and "backend-api" not in seen:
            seen.add("backend-api")
            found.append("backend-api")
    return found


def detect_collisions(target):
    existing = []
    symlinks = []
    for rel in COLLISION_PATHS:
        p = target / rel
        if p.is_symlink():
            symlinks.append(rel)
            existing.append(rel)
        elif p.exists():
            existing.append(rel)
    return existing, symlinks


def shell_quote(val):
    s = str(val)
    if s and all(c.isalnum() or c in "-_./:=" for c in s):
        return s
    return "'" + s.replace("'", "'\"'\"'") + "'"


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--target", default=".", help="target repo path to inspect (read-only)")
    ap.add_argument("--json", action="store_true", help="emit machine-readable JSON")
    args = ap.parse_args()

    target = Path(args.target).resolve()
    if not target.is_dir():
        msg = f"FAIL: target directory does not exist: {target}"
        if args.json:
            print(json.dumps({"error": msg}, indent=2))
        else:
            print(msg, file=sys.stderr)
        return 1

    self_target = target == ROOT or ROOT in target.parents
    git_state, git_root = git_info(target)
    harnesses = detect_harnesses(target)
    profiles = detect_profiles(target)
    collisions, symlinks = detect_collisions(target)
    warnings = []

    if self_target:
        warnings.append("Target resolves inside pack repo root; install.sh will refuse self-install.")
    if git_state in ("not-git", "zero-commit"):
        warnings.append(f"git_state={git_state}: create baseline commit after install before Phase 7 diff checks.")
    if "copilot" in harnesses and git_root and Path(git_root) != target:
        warnings.append(f"copilot reads .github/ from git root ({git_root}), not {target}.")
    if "skills-lock.json" in collisions or ".agents/skills" in collisions:
        warnings.append("Existing skills detected; consider --no-skills to avoid double-loading or collisions.")
    if symlinks:
        warnings.append(f"Symlink hazard(s) detected: {', '.join(symlinks)} (install.sh will refuse).")

    rec_harness = harnesses[0] if len(harnesses) == 1 else (harnesses[0] if harnesses else "opencode")
    cmd_parts = [
        "sh",
        shell_quote(ROOT / "scripts/install.sh"),
        "--target", shell_quote(target),
        "--harness", rec_harness,
        "--skill-tier", "standard",
        "--include-scripts",
        "--include-checklists",
    ]
    if profiles:
        cmd_parts.extend(["--profile", ",".join(profiles)])

    report = {
        "target": str(target),
        "pack_root": str(ROOT),
        "self_target": self_target,
        "git_state": git_state,
        "git_root": git_root,
        "detected_harnesses": harnesses,
        "detected_profiles": profiles,
        "collisions": collisions,
        "symlink_hazards": symlinks,
        "warnings": warnings,
        "recommended_cmd": " ".join(cmd_parts),
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"DETECT: target={target}")
        print(f"  git_state={git_state}" + (f" git_root={git_root}" if git_root else ""))
        print(f"  harnesses={','.join(harnesses) or 'none'}")
        print(f"  profiles={','.join(profiles) or 'none'}")
        print(f"  collisions={','.join(collisions) or 'none'}")
        if symlinks:
            print(f"  symlink_hazards={','.join(symlinks)}")
        for w in warnings:
            print(f"  WARN: {w}")
        print(f"  recommended_cmd: {report['recommended_cmd']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
