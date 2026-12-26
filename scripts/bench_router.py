#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Measure Tier 1 startup and Tier 2 router token footprint; validate 10 router A/B cases."""
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".agents/skills"
ROUTER = ROOT / ".opencode/skills/sdlc-auto-route/SKILL.md"
AGENTS = ROOT / "AGENTS.md"
TIERS = ROOT / "profiles/skill-tiers.json"
CASES = ROOT / "evals/cases/router_ab.json"
WORKFLOWS = ROOT / "profiles/workflows"
COMMANDS = ROOT / ".opencode/commands"


def frontmatter(path):
    text = path.read_text(encoding="utf-8")
    if not text.startswith("---\n"):
        raise ValueError(f"missing frontmatter: {path}")
    return yaml.safe_load(text.split("---", 2)[1]) or {}


def est_tokens(text):
    return len(text) / 4.0


def tier1(selected_names, base_tokens):
    # Tier 1 = only YAML name + description per always-on skill + router + AGENTS.md
    skill_tokens = 0.0
    for name in selected_names:
        fm = frontmatter(SKILLS / name / "SKILL.md")
        skill_tokens += est_tokens(f"{fm.get('name', '')}\n{fm.get('description', '')}")
    return base_tokens + skill_tokens


def main():
    tiers = json.loads(TIERS.read_text(encoding="utf-8"))
    available = sorted(d.name for d in SKILLS.iterdir() if d.is_dir() and (d / "SKILL.md").is_file())
    router_text = ROUTER.read_text(encoding="utf-8")
    base_tokens = est_tokens(AGENTS.read_text(encoding="utf-8")) + est_tokens(router_text)
    counts = {
        "core": [s for s in available if s in set(tiers["core"])],
        "standard": [s for s in available if s in set(tiers["standard"])],
        "full": available,
    }
    results = {t: tier1(names, base_tokens) for t, names in counts.items()}
    full = results["full"]

    print("Tier 1 startup token estimate (chars / 4; YAML name + description only + router + AGENTS.md)")
    print(f"{'Tier':<10} {'Skills':>7} {'Tokens':>9} {'Saved vs full':>15} {'Reduction':>11}")
    for t in ("core", "standard", "full"):
        saved = full - results[t]
        pct = 100 * saved / full if full else 0
        print(f"{t:<10} {len(counts[t]):>7} {results[t]:>9.0f} {saved:>15.0f} {pct:>10.1f}%")
    lines = len(router_text.splitlines())
    print(f"\nTier 2 router: {ROUTER.relative_to(ROOT)} — {lines} lines (<120), {est_tokens(router_text):.0f} est tokens")

    data = json.loads(CASES.read_text(encoding="utf-8"))
    cases = data["cases"]
    errors = []
    if len(cases) != 10:
        errors.append(f"expected 10 cases, found {len(cases)}")
    kinds = {}
    for c in cases:
        kinds[c["kind"]] = kinds.get(c["kind"], 0) + 1
        if not (COMMANDS / (c["expected_command"].lstrip("/") + ".md")).is_file():
            errors.append(f"{c['id']}: unknown command {c['expected_command']}")
        if not (WORKFLOWS / (c["expected_profile"] + ".json")).is_file():
            errors.append(f"{c['id']}: unknown profile {c['expected_profile']}")
        if "trigger_rule" in c and c["trigger_rule"] not in router_text:
            errors.append(f"{c['id']}: trigger rule {c['trigger_rule']} missing from router")
        if c.get("non_interference"):
            if not c.get("command", "").startswith("/sdlc-"):
                errors.append(f"{c['id']}: non-interference case needs explicit /sdlc-* command")
            if "Yield" not in router_text or c["command"] not in router_text:
                errors.append(f"{c['id']}: yield rule missing {c['command']}")
    if kinds != {"fast": 3, "full": 3, "ambiguous": 2, "explicit": 2}:
        errors.append(f"unexpected case mix: {kinds}")
    print(f"ROUTER_CASES: total={len(cases)} mix={kinds} errors={len(errors)}")
    for e in errors:
        print("  FAIL:", e)
    return 1 if errors or lines >= 120 else 0


if __name__ == "__main__":
    sys.exit(main())
