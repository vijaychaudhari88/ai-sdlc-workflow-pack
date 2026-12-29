#!/usr/bin/env python3
"""Read-only target repo inspector for agent-first ai-sdlc-workflow-pack installs."""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

HARNESS_MARKERS = {
    "dsh": (".dsh",),
    "opencode": (".opencode", "opencode.json", "opencode.jsonc"),
    "claude": (".claude", "CLAUDE.md"),
    "codex": (".codex",),
    "antigravity": (".agents/workflows",),
    "cursor": (".cursor",),
    "copilot": (".github/prompts", ".github/copilot-instructions.md"),
    "gemini": (".gemini", "GEMINI.md"),
    "windsurf": (".windsurf",),
}

CONTROL_PLANE_MARKERS = {
    "t3": (".t3",),
    "orca": (".orca",),
}

SKIP_DIRS = frozenset({
    ".git", ".agents", ".opencode", ".claude",
    "node_modules", ".venv", "venv", "vendor",
    "target", "dist", "build", ".next",
    "__pycache__", ".gradle", "Pods", "bin", "obj",
})

MANIFEST_PROFILES = (
    ("build.gradle.kts", "android"),
    ("build.gradle", "android"),
    ("AndroidManifest.xml", "android"),
    ("Package.swift", "ios"),
    ("package.json", "web"),
    ("pom.xml", "backend-api"),
    ("go.mod", "backend-api"),
    ("requirements.txt", "backend-api"),
)

AMBIGUOUS_MANIFESTS = {
    "pyproject.toml": ("cli-scripts", "backend-api", "library-sdk"),
    "Cargo.toml": ("cli-scripts", "backend-api", "library-sdk"),
    "meson.build": ("cli-scripts", "library-sdk", "linux"),
    "Directory.Packages.props": ("backend-api", "cli-scripts", "library-sdk", "windows"),
}

DOTNET_CANDIDATES = ("backend-api", "cli-scripts", "library-sdk", "windows")
APPLE_CANDIDATES = ("ios", "macos")

PBXP_KEY_RE = re.compile(r'^\s*(?:SDKROOT|SUPPORTED_PLATFORMS)\s*=\s*"?([^";]+)"?\s*;', re.MULTILINE)
PODFILE_IOS_RE = re.compile(r"^\s*platform\s+:ios\b", re.MULTILINE)
PODFILE_OSX_RE = re.compile(r"^\s*platform\s+:(?:osx|macos)\b", re.MULTILINE)
TFM_RE = re.compile(r"<targetframeworks?>(.*?)</targetframeworks?>", re.IGNORECASE | re.DOTALL)

COLLISION_PATHS = (
    "AGENTS.md",
    "CLAUDE.md",
    "GEMINI.md",
    ".github/copilot-instructions.md",
    ".agents/skills",
    ".agents/rules",
    ".claude/skills",
    ".opencode/skills",
    ".opencode/agents",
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


def detect_control_planes(target):
    found = []
    for name, markers in CONTROL_PLANE_MARKERS.items():
        if any((target / m).exists() or (target / m).is_symlink() for m in markers):
            found.append(name)
    if any(k.startswith("ORCA_") for k in os.environ) and "orca" not in found:
        found.append("orca")
    return found


def detect_foreign_skills(target):
    skills_dir = target / ".agents" / "skills"
    if not skills_dir.is_dir() or skills_dir.is_symlink():
        return []
    pack_skills = {
        d.name for d in (ROOT / ".agents" / "skills").iterdir() if d.is_dir()
    } | {"sdlc-auto-route"}
    foreign = []
    try:
        for child in sorted(skills_dir.iterdir()):
            if child.is_dir() and child.name not in pack_skills:
                if (child / "SKILL.md").is_file() or (child / "SKILL.md").is_symlink():
                    foreign.append(child.name)
    except OSError:
        pass
    return foreign


def classify_xcodeproj(xp_dir):
    pbx = xp_dir / "project.pbxproj"
    if pbx.is_symlink() or not pbx.is_file():
        return None, list(APPLE_CANDIDATES)
    try:
        text = pbx.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None, list(APPLE_CANDIDATES)
    has_ios = False
    has_mac = False
    for val in PBXP_KEY_RE.findall(text):
        low = val.lower()
        if "iphoneos" in low or "iphonesimulator" in low:
            has_ios = True
        if "macosx" in low:
            has_mac = True
    if has_mac and not has_ios:
        return "macos", None
    if has_ios and not has_mac:
        return "ios", None
    return None, list(APPLE_CANDIDATES)


def classify_podfile_lock(parent_dir):
    podfile = parent_dir / "Podfile"
    if podfile.is_symlink() or not podfile.is_file():
        return None, list(APPLE_CANDIDATES)
    try:
        text = podfile.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None, list(APPLE_CANDIDATES)
    has_ios = bool(PODFILE_IOS_RE.search(text))
    has_mac = bool(PODFILE_OSX_RE.search(text))
    if has_mac and not has_ios:
        return "macos", None
    if has_ios and not has_mac:
        return "ios", None
    return None, list(APPLE_CANDIDATES)


def classify_csproj(path):
    try:
        text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return None, list(DOTNET_CANDIDATES)
    low = text.lower()
    if "microsoft.net.sdk.web" in low:
        return "backend-api", None
    tfm_blob = " ".join(m.lower() for m in TFM_RE.findall(text))
    if "-windows" in tfm_blob or "<usewpf>true</usewpf>" in low or "<usewindowsforms>true</usewindowsforms>" in low:
        return "windows", None
    return None, list(DOTNET_CANDIDATES)


def detect_profiles(target):
    found = []
    seen = set()
    manifests = []
    symlink_manifests = []
    candidates_map = {}
    # Depth <= 2 relative to target (target/*/*), ignoring hidden/build/harness/dependency dirs.
    dirs = [target]
    try:
        for child in sorted(target.iterdir()):
            if child.name in SKIP_DIRS or child.name.startswith(".") or not child.is_dir() or child.is_symlink():
                continue
            dirs.append(child)
            for grand in sorted(child.iterdir()):
                if grand.name in SKIP_DIRS or grand.name.startswith(".") or not grand.is_dir() or grand.is_symlink():
                    continue
                dirs.append(grand)
    except OSError:
        pass

    def add_profile(prof):
        if prof not in seen:
            seen.add(prof)
            found.append(prof)

    def rel(p):
        try:
            return p.relative_to(target).as_posix()
        except ValueError:
            return p.name

    def check_manifest_symlink(p):
        if p.is_symlink():
            symlink_manifests.append(rel(p))
            return True
        return False

    for d in dirs:
        for fname, prof in MANIFEST_PROFILES:
            p = d / fname
            if check_manifest_symlink(p):
                continue
            if p.is_file():
                manifests.append(rel(p))
                add_profile(prof)
        for xp in sorted(d.glob("*.xcodeproj")):
            if check_manifest_symlink(xp):
                continue
            if xp.is_dir():
                r = rel(xp)
                manifests.append(r)
                prof, cands = classify_xcodeproj(xp)
                if prof:
                    add_profile(prof)
                else:
                    candidates_map[r] = cands
        podlock = d / "Podfile.lock"
        if check_manifest_symlink(podlock):
            pass
        elif podlock.is_file():
            r = rel(podlock)
            manifests.append(r)
            prof, cands = classify_podfile_lock(d)
            if prof:
                add_profile(prof)
            else:
                candidates_map[r] = cands
        deb_ctrl = d / "debian" / "control"
        if not (d / "debian").is_symlink() and not check_manifest_symlink(deb_ctrl) and deb_ctrl.is_file():
            manifests.append(rel(deb_ctrl))
            add_profile("linux")
        for csproj in sorted(d.glob("*.csproj")):
            if check_manifest_symlink(csproj):
                continue
            if csproj.is_file():
                r = rel(csproj)
                manifests.append(r)
                prof, cands = classify_csproj(csproj)
                if prof:
                    add_profile(prof)
                else:
                    candidates_map[r] = cands
        for fname, cands in AMBIGUOUS_MANIFESTS.items():
            p = d / fname
            if check_manifest_symlink(p):
                continue
            if p.is_file():
                r = rel(p)
                manifests.append(r)
                candidates_map[r] = list(cands)
    return found, sorted(set(manifests)), candidates_map, sorted(set(symlink_manifests))


def detect_collisions(target):
    existing = []
    symlinks = []
    seen_sym = set()
    for rel in COLLISION_PATHS:
        p = target / rel
        if p.is_symlink():
            if rel not in seen_sym:
                symlinks.append(rel)
                seen_sym.add(rel)
            existing.append(rel)
        elif p.exists():
            existing.append(rel)
    for markers in HARNESS_MARKERS.values():
        for rel in markers:
            p = target / rel
            if p.is_symlink() and rel not in seen_sym:
                symlinks.append(rel)
                seen_sym.add(rel)
    return existing, symlinks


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
    control_planes = detect_control_planes(target)
    foreign_skills = [] if self_target else detect_foreign_skills(target)
    profiles, manifests, profile_candidates, symlink_manifests = detect_profiles(target)
    collisions, symlinks = detect_collisions(target)
    for sm in symlink_manifests:
        if sm not in symlinks:
            symlinks.append(sm)
    symlinks = sorted(set(symlinks))
    has_profile = (target / ".sdlc-profile.json").is_file()
    has_install_stamp = (target / ".sdlc-install.json").is_file()
    warnings = []

    if self_target:
        warnings.append("Target resolves inside pack repo root; install.sh will refuse self-install.")
    if git_state in ("not-git", "zero-commit"):
        warnings.append(f"git_state={git_state}: create baseline commit after install before Phase 7 diff checks.")
    if "copilot" in harnesses and git_root and Path(git_root) != target:
        warnings.append(f"copilot reads .github/ from git root ({git_root}), not {target}.")
    if "skills-lock.json" in collisions or ".agents/skills" in collisions or foreign_skills:
        warnings.append("Existing or foreign skills detected; consider --no-skills to avoid double-loading or collisions.")
    if foreign_skills:
        warnings.append(f"Foreign skill(s) in .agents/skills/: {', '.join(foreign_skills[:10])}")
    if (target / ".t3" / "setup-running").exists():
        warnings.append(".t3/setup-running marker detected; wait for T3 Code setup before concurrent package installs.")
    if symlinks:
        warnings.append(f"Symlink hazard(s) detected: {', '.join(symlinks)} (install.sh will refuse).")
    if has_profile:
        warnings.append("Existing .sdlc-profile.json detected; review before replacing or upgrading profiles.")
    if profile_candidates:
        for m, cands in sorted(profile_candidates.items()):
            warnings.append(f"Ambiguous manifest {m}: choose from {', '.join(cands)}.")

    rec_harness = harnesses[0] if harnesses else "universal"
    if self_target or (not profiles and profile_candidates):
        cmd_parts = []
    elif has_install_stamp and profiles:
        cmd_parts = [
            "sh",
            shlex.quote(str(ROOT / "scripts/install.sh")),
            "--upgrade",
            "--profile", ",".join(profiles),
            "--target", shlex.quote(str(target)),
        ]
    elif has_install_stamp and not profiles:
        cmd_parts = []
    else:
        cmd_parts = [
            "sh",
            shlex.quote(str(ROOT / "scripts/install.sh")),
            "--target", shlex.quote(str(target)),
            "--preset", "full",
            "--harness", rec_harness,
        ]
        if profiles:
            cmd_parts.extend(["--profile", ",".join(profiles)])

    report = {
        "target": str(target),
        "pack_root": str(ROOT),
        "self_target": self_target,
        "git_state": git_state,
        "git_root": git_root,
        "has_profile": has_profile,
        "has_install_stamp": has_install_stamp,
        "detected_harnesses": harnesses,
        "detected_control_planes": control_planes,
        "foreign_skills": foreign_skills,
        "detected_manifests": manifests,
        "detected_profiles": profiles,
        "profile_candidates": profile_candidates,
        "collisions": collisions,
        "symlink_hazards": symlinks,
        "warnings": warnings,
        "recommended_cmd": " ".join(cmd_parts) if cmd_parts else None,
    }

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"DETECT: target={target}")
        print(f"  git_state={git_state}" + (f" git_root={git_root}" if git_root else ""))
        print(f"  has_profile={has_profile} has_install_stamp={has_install_stamp}")
        print(f"  harnesses={','.join(harnesses) or 'none'}")
        if control_planes:
            print(f"  control_planes={','.join(control_planes)}")
        if foreign_skills:
            print(f"  foreign_skills={','.join(foreign_skills)}")
        print(f"  manifests={','.join(manifests) or 'none'}")
        print(f"  profiles={','.join(profiles) or 'none (stack-agnostic)'}")
        print(f"  collisions={','.join(collisions) or 'none'}")
        if symlinks:
            print(f"  symlink_hazards={','.join(symlinks)}")
        for w in warnings:
            print(f"  WARN: {w}")
        if report["recommended_cmd"]:
            print(f"  recommended_cmd: {report['recommended_cmd']}")
        elif self_target:
            print("  recommended_cmd: none (target resolves inside pack repo root)")
        elif profile_candidates:
            print("  recommended_cmd: none (ambiguous manifest(s) only; choose profile(s) from profile_candidates)")
        else:
            print("  recommended_cmd: none (already installed; no profile manifests detected)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
