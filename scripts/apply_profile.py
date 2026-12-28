#!/usr/bin/env python3
"""Resolve and stack project-type profiles into .sdlc-profile.json + docs/profile.md."""
import argparse
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_PROFILES_DIR = ROOT / "profiles"
REQUIRED_KEYS = (
    "id", "name", "summary", "runtime_env", "verify_stack", "release_model",
    "manifests", "recommended_skills", "optional_external_tools",
)
STACK_TIERS = ("static", "unit", "visual", "e2e", "release_gate")
RECOVERIES = {"rollback", "halt-and-hotfix", "yank-and-revert", "forward-fix"}
VALID_ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")


def union(*lists):
    out = []
    for items in lists:
        for item in items:
            if item not in out:
                out.append(item)
    return out


def load_profile(name, profiles_dir):
    if not VALID_ID.match(name):
        raise ValueError(f"invalid profile id: {name!r}")
    path = profiles_dir / f"{name}.json"
    if not path.is_file():
        raise ValueError(f"profile not found: {path} (available: {', '.join(sorted(p.stem for p in profiles_dir.glob('*.json')))})")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc
    missing = [k for k in REQUIRED_KEYS if k not in data]
    if missing:
        raise ValueError(f"{path.name}: missing required keys: {', '.join(missing)}")
    if data["id"] != name:
        raise ValueError(f"{path.name}: id must equal filename stem ({name!r} != {data['id']!r})")
    vs = data["verify_stack"]
    if not isinstance(vs, dict) or any(k not in vs or not isinstance(vs[k], list) for k in STACK_TIERS):
        raise ValueError(f"{path.name}: verify_stack must define list tiers {STACK_TIERS}")
    rm = data["release_model"]
    if not isinstance(rm, dict) or not all(k in rm for k in ("strategy", "recovery", "notes")):
        raise ValueError(f"{path.name}: release_model needs strategy, recovery, notes")
    if rm["recovery"] not in RECOVERIES:
        raise ValueError(f"{path.name}: unknown recovery {rm['recovery']!r} (choose from {sorted(RECOVERIES)})")
    for key in ("manifests", "recommended_skills", "optional_external_tools"):
        if not isinstance(data[key], list):
            raise ValueError(f"{path.name}: {key} must be a list")
    guide = data.get("docs_guide")
    if guide is not None:
        if not isinstance(guide, str) or guide.startswith("/") or ".." in Path(guide).parts:
            raise ValueError(f"{path.name}: docs_guide must be a relative repo path")
    return data


def merge(profiles):
    return {
        "profiles": [p["id"] for p in profiles],
        "name": " + ".join(p["name"] for p in profiles),
        "summary": " | ".join(p["summary"] for p in profiles),
        "runtime_env": " | ".join(p["runtime_env"] for p in profiles),
        "verify_stack": {tier: union(*(p["verify_stack"][tier] for p in profiles)) for tier in STACK_TIERS},
        "release_model": [
            {"profile": p["id"], "strategy": p["release_model"]["strategy"],
             "recovery": p["release_model"]["recovery"], "notes": p["release_model"]["notes"]}
            for p in profiles
        ],
        "manifests": union(*(p["manifests"] for p in profiles)),
        "recommended_skills": union(*(p["recommended_skills"] for p in profiles)),
        "optional_external_tools": union(*(p["optional_external_tools"] for p in profiles)),
        "docs_guides": union(*([p["docs_guide"]] if p.get("docs_guide") else [] for p in profiles)),
    }


def markdown(merged):
    lines = [
        "# Active Project Profile",
        "",
        f"- **Profiles:** {', '.join(merged['profiles'])}",
        f"- **Name:** {merged['name']}",
        f"- **Runtime env:** {merged['runtime_env']}",
        f"- **Machine-readable source:** `.sdlc-profile.json`",
        "",
        "## Verify Stack (read by `sdlc-qa` / `sdlc-coding`)",
        "",
    ]
    for tier in STACK_TIERS:
        lines.append(f"### {tier}")
        for item in merged["verify_stack"][tier]:
            lines.append(f"- {item}")
        lines.append("")
    lines += ["## Protected Manifests", ""]
    for m in merged["manifests"]:
        lines.append(f"- `{m}`")
    lines += ["", "## Release & Recovery Rules", ""]
    for rm in merged["release_model"]:
        lines.append(f"- **{rm['profile']}** — strategy: {rm['strategy']}; recovery: **{rm['recovery']}**")
        lines.append(f"  - {rm['notes']}")
    lines += ["", "## Recommended Skills & Optional Tools", ""]
    lines.append("- Skills: " + ", ".join(f"`{s}`" for s in merged["recommended_skills"]))
    lines.append("- Tools: " + ", ".join(f"`{t}`" for t in merged["optional_external_tools"]))
    if merged["docs_guides"]:
        lines += ["", "## In-Depth Guides", ""]
        for g in merged["docs_guides"]:
            lines.append(f"- [{g}]({g})")
    lines.append("")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--profile", action="append", default=[], help="profile id (repeatable or comma-separated)")
    ap.add_argument("--target", default=".", help="target repo root")
    ap.add_argument("--profiles-dir", default=str(DEFAULT_PROFILES_DIR), help="directory holding <id>.json")
    ap.add_argument("--dry-run", action="store_true", help="print merged summary without writing")
    ap.add_argument("--force", action="store_true", help="allow overwriting existing profile files")
    ap.add_argument("--detect", action="store_true", help="scan target manifests read-only and suggest profiles")
    ap.add_argument("--json", action="store_true", help="emit JSON output (with --detect)")
    args = ap.parse_args()

    if args.detect:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import detect_target
        argv = ["detect_target.py", "--target", args.target]
        if args.json:
            argv.append("--json")
        sys.argv = argv
        return detect_target.main()

    names = []
    for raw in args.profile:
        for part in raw.split(","):
            part = part.strip()
            if part and part not in names:
                names.append(part)
    if not names:
        print("FAIL: at least one --profile is required")
        return 2

    profiles_dir = Path(args.profiles_dir).resolve()
    target = Path(args.target).resolve()
    try:
        profiles = [load_profile(n, profiles_dir) for n in names]
    except ValueError as exc:
        print(f"FAIL: {exc}")
        return 1

    merged = merge(profiles)
    summary = markdown(merged)
    print(f"PROFILE_RESOLVE: profiles={','.join(merged['profiles'])} "
          f"manifests={len(merged['manifests'])} skills={len(merged['recommended_skills'])} "
          f"guides={len(merged['docs_guides'])}")
    if args.dry_run:
        print("PROFILE_DRY_RUN: target unchanged")
        print(summary)
        return 0

    out_json = target / ".sdlc-profile.json"
    out_md = target / "docs" / "profile.md"
    if not args.force:
        for p in (out_json, out_md):
            if p.exists():
                print(f"FAIL: {p} already exists (use --force to replace)")
                return 1

    target.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(merged, indent=2) + "\n", encoding="utf-8")
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_md.write_text(summary, encoding="utf-8")
    for guide in merged["docs_guides"]:
        src = ROOT / guide
        dst = target / guide
        if src.is_file():
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
        else:
            print(f"WARN: guide not found in pack: {guide}")
    print(f"PROFILE: OK target={target} files=.sdlc-profile.json docs/profile.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
