#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Validate our V2 agents and slash commands; warn on vendored upstream quirks."""
import argparse
import ast
import glob
import json
import os
import re
import stat
import sys
from pathlib import Path

import yaml

TOKEN_DIVISORS = {
    "frontmatter": 3.99,
    "skillmd": 4.21,
    "reference": 4.15,
    "artifact": 3.67,
    "legacy": 3.47,
}
TOKEN_FALLBACK = 3.9


def _est_tokens(kind, nbytes):
    return round(nbytes / TOKEN_DIVISORS.get(kind, TOKEN_FALLBACK))


def _frontmatter_bytes(path):
    raw = path.read_bytes()
    if not raw.startswith(b"---\n"):
        return 0
    end = raw.find(b"\n---", 4)
    return (end + 4) if end != -1 else 0


def _print_token_bill():
    roots = [("vendored", SKILLS), ("pack", OWN_SKILLS)]
    rows = []
    for group, base in roots:
        if not base.is_dir():
            continue
        for d in sorted(p for p in base.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()):
            sm = d / "SKILL.md"
            fm_b = _frontmatter_bytes(sm)
            sm_b = sm.stat().st_size
            extra_b = 0
            for md in d.rglob("*.md"):
                if md == sm:
                    continue
                extra_b += md.stat().st_size
            rows.append((
                group, d.name,
                _est_tokens("frontmatter", fm_b),
                _est_tokens("skillmd", sm_b),
                _est_tokens("skillmd", sm_b) + _est_tokens("reference", extra_b),
            ))
    print("TOKEN_BILL (offline heuristic: Opus-class byte divisors, ~7.4% mean / +/-40% worst-case per-file variance)")
    print(f"{'GROUP':<10} {'SKILL':<34} {'PASSIVE':>8} {'INVOKED':>8} {'FULL_RUN':>9}")
    tot_p = tot_i = tot_f = 0
    for grp, name, p, inv, full in rows:
        tot_p += p; tot_i += inv; tot_f += full
        print(f"{grp:<10} {name:<34} {p:>8} {inv:>8} {full:>9}")
    print(f"TOKEN_BILL_TOTAL: skills={len(rows)} passive=~{tot_p} invoked=~{tot_i} full_run=~{tot_f}")
    return 0

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / ".agents/skills"
OWN_SKILLS = ROOT / ".opencode/skills"
AGENTS = ROOT / ".opencode/agents"
CMDS = ROOT / ".opencode/commands"
WORKFLOW_PROFILES = ROOT / "profiles/workflows"

REQUIRED_AGENT_RULES = [
    ("*", "*", "deny"),
    ("browser", "*", "deny"),
    ("skill", "browser", "deny"),
    ("external_directory", "*", "deny"),
    ("webfetch", "*", "deny"),
    ("websearch", "*", "deny"),
    ("subagent", "*", "deny"),
    ("read", "*.env*", "deny"),
    ("skill", "using-superpowers", "deny"),
    ("skill", "brainstorming", "deny"),
    ("skill", "poteto-mode", "deny"),
    ("skill", "using-agent-skills", "deny"),
]
BAD_ACTIONS = {"bash", "task", "tools"}


def frontmatter(path):
    text = Path(path).read_text(encoding="utf-8", errors="replace")
    if not text.startswith("---\n"):
        raise ValueError(f"missing frontmatter: {path}")
    parts = text.split("---", 2)
    return yaml.safe_load(parts[1]) or {}, parts[2]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--token-bill", action="store_true", help="Print offline skill token estimates (passive/invoked/full-run).")
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if args.token_bill:
        return _print_token_bill()
    errors, warnings = [], []
    skill_names = sorted(d.name for d in SKILLS.iterdir() if d.is_dir() and (d / "SKILL.md").is_file())
    own_skill_names = sorted(d.name for d in OWN_SKILLS.iterdir() if d.is_dir() and (d / "SKILL.md").is_file()) if OWN_SKILLS.is_dir() else []
    for name in own_skill_names:
        try:
            fm, _ = frontmatter(OWN_SKILLS / name / "SKILL.md")
            if not isinstance(fm, dict) or fm.get("name") != name or not fm.get("description"):
                errors.append(f"own skill missing name/description: {name}")
            elif len(str(fm["description"])) > 1024:
                errors.append(f"own skill description >1024 chars: {name}")
        except Exception as exc:
            errors.append(f"own skill frontmatter error {name}: {exc}")
    allowed_skills = set(skill_names) | set(own_skill_names)
    if len(skill_names) != len(set(skill_names)):
        errors.append("duplicate skill folder names in .agents/skills/")
    for name in skill_names:
        try:
            fm, _ = frontmatter(SKILLS / name / "SKILL.md")
        except Exception as exc:
            errors.append(f"skill frontmatter error {name}: {exc}")
            continue
        if not isinstance(fm, dict) or not fm.get("name") or not fm.get("description"):
            errors.append(f"skill missing name/description: {name}")
    # Non-fatal warnings for verbatim upstream quirks.
    for base in [SKILLS, CMDS / "addyosmani"]:
        if not base.exists():
            continue
        for p in base.rglob("*"):
            if not p.is_file():
                continue
            rel = p.relative_to(ROOT)
            try:
                if (os.stat(p).st_mode & (stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)) and p.suffix != ".md":
                    warnings.append(f"executable upstream script: {rel}")
                text = p.read_text(encoding="utf-8", errors="replace")
            except Exception:
                continue
            if re.search(r"!\s*`", text):
                warnings.append(f"upstream ! shell block: {rel}")
            if "SUPERPOWERS_DISABLE_TELEMETRY" in text:
                warnings.append(f"upstream telemetry flag reference: {rel}")
            if re.search(r"\b(curl|wget)\s+", text):
                warnings.append(f"upstream network fetch reference: {rel}")
    if (CMDS / "addyosmani").exists():
        for p in sorted((CMDS / "addyosmani").glob("*.md")):
            try:
                fm, _ = frontmatter(p)
                extra = set(fm or {}) - {"description", "allowed-tools", "argument-hint", "name", "disable-model-invocation"}
                if extra:
                    warnings.append(f"foreign upstream command keys {sorted(extra)}: {p.relative_to(ROOT)}")
            except Exception as exc:
                warnings.append(f"upstream command frontmatter quirk {p.name}: {exc}")
    # Our agents
    agent_files = sorted(AGENTS.glob("sdlc-*.md"))
    if len(agent_files) != 11:
        errors.append(f"expected 11 sdlc-* agents, found {len(agent_files)}")
    for p in agent_files:
        try:
            fm, _ = frontmatter(p)
            rules = [(r.get("action"), r.get("resource"), r.get("effect")) for r in fm.get("permissions", [])]
            if fm.get("mode") != "all":
                errors.append(f"{p.name}: mode must be all")
            if not rules or rules[0] != ("*", "*", "deny"):
                errors.append(f"{p.name}: own permissions must start with */*/deny")
            seen_rules = set()
            for r in rules:
                if r in seen_rules:
                    errors.append(f"{p.name}: duplicate permission rule {r}")
                seen_rules.add(r)
            for req in REQUIRED_AGENT_RULES:
                if p.name == "sdlc-foundation.md" and req == ("skill", "no-prose", "deny"):
                    continue
                if req not in rules:
                    errors.append(f"{p.name}: missing rule {req}")
            for r in rules:
                if r[0] in BAD_ACTIONS:
                    errors.append(f"{p.name}: legacy action {r[0]}")
                if r[0] == "skill" and r[2] == "allow" and r[1] != "principle-*":
                    if r[1] not in allowed_skills:
                        errors.append(f"{p.name}: allowed skill missing on disk: {r[1]}")
                if r[0] == "subagent" and r[2] == "allow":
                    allowed_subs = {"sdlc-coding", "sdlc-review", "sdlc-qa"} | {
                        f.stem for f in AGENTS.glob("egm-*.md")}
                    if r[1] not in allowed_subs:
                        errors.append(f"{p.name}: unknown subagent allowlist target {r[1]}")
        except Exception as exc:
            errors.append(f"agent parse error {p.name}: {exc}")
    # Read-only EGM Goldfish subagents (thin wrappers over vendor/agents/egm/*.md)
    egm_files = sorted(AGENTS.glob("egm-*.md"))
    if len(egm_files) != 6:
        errors.append(f"expected 6 egm-* subagents, found {len(egm_files)}")
    for p in egm_files:
        try:
            fm, body = frontmatter(p)
            rules = [(r.get("action"), r.get("resource"), r.get("effect")) for r in fm.get("permissions", [])]
            if fm.get("mode") != "subagent":
                errors.append(f"{p.name}: mode must be subagent")
            if not rules or rules[0] != ("*", "*", "deny"):
                errors.append(f"{p.name}: own permissions must start with */*/deny")
            seen_rules = set()
            for r in rules:
                if r in seen_rules:
                    errors.append(f"{p.name}: duplicate permission rule {r}")
                seen_rules.add(r)
            for action in ("edit", "shell", "subagent", "browser", "external_directory", "webfetch", "websearch"):
                if (action, "*", "deny") not in rules:
                    errors.append(f"{p.name}: missing deny {action}/*/deny")
            for req in REQUIRED_AGENT_RULES:
                if req[0] == "subagent":
                    continue
                if req not in rules:
                    errors.append(f"{p.name}: missing rule {req}")
            for r in rules:
                if r[0] in BAD_ACTIONS:
                    errors.append(f"{p.name}: legacy action {r[0]}")
            m = re.search(r"vendor/agents/egm/[a-z_]+\.md", body)
            if not m or not (ROOT / m.group(0)).is_file():
                errors.append(f"{p.name}: missing or invalid verbatim persona path")
            if "2 subagents in parallel" not in body:
                errors.append(f"{p.name}: missing max-2 parallel rule")
        except Exception as exc:
            errors.append(f"egm subagent parse error {p.name}: {exc}")
    # Our commands
    cmd_files = sorted(CMDS.glob("sdlc*.md"))
    if len(cmd_files) != 25:
        errors.append(f"expected 25 /sdlc* commands, found {len(cmd_files)}")
    for p in cmd_files:
        try:
            fm, body = frontmatter(p)
            if set(fm or {}) != {"description", "agent"}:
                errors.append(f"{p.name}: frontmatter keys must be description and agent only")
            if not (AGENTS / (str(fm.get("agent")) + ".md")).exists():
                errors.append(f"{p.name}: target agent missing: {fm.get('agent')}")
            if re.search(r"!\s*`", body):
                errors.append(f"{p.name}: contains ! shell block")
        except Exception as exc:
            errors.append(f"command parse error {p.name}: {exc}")
    profiles = sorted((ROOT / "profiles").glob("*.json"))
    required_profile_keys = {
        "id", "name", "summary", "runtime_env", "verify_stack", "release_model",
        "manifests", "recommended_skills", "optional_external_tools",
    }
    for p in profiles:
        if p.name == "skill-tiers.json":
            continue  # tier allowlist config, not a project-type profile
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            missing = required_profile_keys - set(data)
            if missing:
                errors.append(f"profile {p.name}: missing keys {sorted(missing)}")
            if data.get("id") != p.stem:
                errors.append(f"profile {p.name}: id must equal filename stem")
            if set(data.get("verify_stack", {})) != {"static", "unit", "visual", "e2e", "release_gate"}:
                errors.append(f"profile {p.name}: verify_stack tiers incomplete")
            if not {"strategy", "recovery", "notes"} <= set(data.get("release_model", {})):
                errors.append(f"profile {p.name}: release_model incomplete")
        except Exception as exc:
            errors.append(f"profile parse error {p.name}: {exc}")
    tiers_path = ROOT / "profiles/skill-tiers.json"
    if not tiers_path.is_file():
        errors.append("missing profiles/skill-tiers.json")
        tiers = {}
    else:
        try:
            tiers = json.loads(tiers_path.read_text(encoding="utf-8"))
            for tier in ("core", "standard"):
                ids = tiers.get(tier)
                if not isinstance(ids, list):
                    errors.append(f"skill-tiers.json: {tier} must be a list")
                    continue
                missing_skills = [s for s in ids if s not in skill_names]
                if missing_skills:
                    errors.append(f"skill-tiers.json {tier}: unknown skills {missing_skills}")
            if tiers.get("full") is not None:
                errors.append("skill-tiers.json: full must be null (all 113 skills)")
            if not set(tiers.get("core", [])) <= set(tiers.get("standard", [])):
                errors.append("skill-tiers.json: core must be a subset of standard")
        except Exception as exc:
            errors.append(f"skill-tiers.json parse error: {exc}")
    workflows = sorted(WORKFLOW_PROFILES.glob("*.json")) if WORKFLOW_PROFILES.is_dir() else []
    required_workflow_keys = {
        "id", "command", "phases", "max_ci_retry_rounds", "required_gates", "recommended_skills",
    }
    for p in workflows:
        try:
            data = json.loads(p.read_text(encoding="utf-8"))
            missing = required_workflow_keys - set(data)
            if missing:
                errors.append(f"workflow profile {p.name}: missing keys {sorted(missing)}")
            if data.get("id") != p.stem:
                errors.append(f"workflow profile {p.name}: id must equal filename stem")
            if not isinstance(data.get("phases"), list) or not all(isinstance(x, int) for x in data["phases"]):
                errors.append(f"workflow profile {p.name}: phases must be a list of ints")
            if not isinstance(data.get("required_gates"), list) or not isinstance(data.get("recommended_skills"), list):
                errors.append(f"workflow profile {p.name}: gates/skills must be lists")
        except Exception as exc:
            errors.append(f"workflow profile parse error {p.name}: {exc}")
    # Link containment check for pack-owned .opencode/ markdown files.
    for p in sorted((ROOT / ".opencode").rglob("*.md")):
        if "addyosmani" in p.relative_to(ROOT).parts:
            continue
        in_fence = False
        for lineno, line in enumerate(p.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
            if re.match(r"^\s*(```|~~~)", line):
                in_fence = not in_fence
                continue
            if in_fence:
                continue
            cleaned = re.sub(r"`[^`]*`", "", line)
            for raw_target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", cleaned):
                tgt = raw_target.strip().strip("<>").split()[0] if raw_target.strip() else ""
                if not tgt or tgt.startswith(("#", "http://", "https://", "mailto:", "tel:", "data:")):
                    continue
                rel_part = tgt.split("#", 1)[0].split("?", 1)[0]
                if not rel_part:
                    continue
                resolved = (p.parent / rel_part).resolve() if not rel_part.startswith("/") else Path(rel_part)
                try:
                    resolved.relative_to(ROOT.resolve())
                except ValueError:
                    errors.append(f"{p.relative_to(ROOT)}:{lineno}: link escapes repo: {tgt}")
                    continue
                if not resolved.exists():
                    errors.append(f"{p.relative_to(ROOT)}:{lineno}: broken relative link: {tgt}")
    # Portability checks: 1-level nesting, agentskills.io name/desc limits, strict YAML booleans.
    skill_name_re = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")
    desc_gt_500 = 0
    for base in (SKILLS, OWN_SKILLS):
        if not base.is_dir():
            continue
        for sm in sorted(base.rglob("SKILL.md")):
            rel_parts = sm.relative_to(base).parts
            if len(rel_parts) != 2:
                errors.append(f"nested SKILL.md violates 1-level layout: {sm.relative_to(ROOT)}")
        for d in sorted(p for p in base.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()):
            try:
                fm, _ = frontmatter(d / "SKILL.md")
            except Exception:
                continue
            if not isinstance(fm, dict):
                continue
            sname = fm.get("name")
            if not isinstance(sname, str) or not (1 <= len(sname) <= 64) or "--" in sname or not skill_name_re.match(sname) or sname != d.name:
                errors.append(f"agentskills.io invalid name in {d.relative_to(ROOT)}: {sname!r}")
            sdesc = fm.get("description")
            if not isinstance(sdesc, str) or not (1 <= len(sdesc) <= 1024):
                errors.append(f"agentskills.io invalid description length in {d.relative_to(ROOT)}")
            elif len(sdesc) > 500:
                desc_gt_500 += 1
            for bk in ("disable-model-invocation", "user-invocable"):
                if bk in fm and not isinstance(fm[bk], bool):
                    errors.append(f"non-boolean {bk} in {d.relative_to(ROOT)}: {fm[bk]!r} (dsh drops skill)")
    # Portability scan: flag accidental hardcoded scratch or device-specific paths in pack-owned files.
    portability_errors = 0
    hardcoded_tmp_re = re.compile(r"(?<![A-Za-z0-9_$-])/" + "tmp/")
    hardcoded_dev_re = re.compile(r"/data/user/0/" + r"ai\.antigem")
    # Allowlist pattern-definition and Android clean-profile fallback lines only.
    tmp_allow = {"scripts/check_careful.py"}
    dev_allow = {"scripts/check_clean_profile.sh"}
    scan_targets = [ROOT / "scripts", ROOT / "templates", ROOT / "profiles", ROOT / ".githooks", ROOT / "docs/CONTROL_PLANES.md"]
    for tgt in scan_targets:
        paths = [tgt] if tgt.is_file() else (sorted(tgt.rglob("*")) if tgt.is_dir() else [])
        for p in paths:
            if not p.is_file() or p.suffix == ".pyc" or "__pycache__" in p.parts:
                continue
            rel = p.relative_to(ROOT).as_posix()
            try:
                text = p.read_text(encoding="utf-8")
            except Exception:
                continue
            for lineno, line in enumerate(text.splitlines(), 1):
                if rel not in tmp_allow and hardcoded_tmp_re.search(line):
                    errors.append(f"hardcoded scratch path in {rel}:{lineno}")
                    portability_errors += 1
                if rel not in dev_allow and hardcoded_dev_re.search(line):
                    errors.append(f"hardcoded device path in {rel}:{lineno}")
                    portability_errors += 1
    # Validate aliases/manifest.json, 56 ALIAS.md files, data/harnesses.json, and handoff.py parity.
    alias_count = 0
    manifest_path = ROOT / "aliases/manifest.json"
    if not manifest_path.is_file():
        errors.append("missing aliases/manifest.json")
    else:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            a_entries = manifest.get("aliases") or []
            alias_count = len(a_entries)
            if alias_count != 56:
                errors.append(f"expected 56 aliases in aliases/manifest.json, found {alias_count}")
            a_ids = [e.get("id") for e in a_entries]
            if len(set(a_ids)) != len(a_ids):
                errors.append("duplicate alias IDs in aliases/manifest.json")
            valid_targets = set(a_ids) | {"done", None}
            valid_phases = {"0", "1", "2", "3", "3b", "4", "5", "6", "7", "8", "9", "fb"}
            agent_stems = {p.stem for p in AGENTS.glob("sdlc-*.md")}
            allowed_alias_keys = {"name", "description", "compatibility", "metadata", "allowed-tools"}
            alias_name_re = re.compile(r"^[a-z0-9](?:[a-z0-9-]*[a-z0-9])?$")
            for e in a_entries:
                aid = e.get("id")
                if e.get("phase") not in valid_phases:
                    errors.append(f"alias {aid}: invalid phase {e.get('phase')!r}")
                if e.get("owner_agent") not in agent_stems:
                    errors.append(f"alias {aid}: unknown owner_agent {e.get('owner_agent')!r}")
                for sk in (e.get("skills") or []):
                    if sk not in allowed_skills:
                        errors.append(f"alias {aid}: unknown skill {sk!r}")
                for k in ("next_full", "next_fast", "next_on_fail"):
                    if e.get(k) not in valid_targets:
                        errors.append(f"alias {aid}: unresolved {k}={e.get(k)!r}")
                for o in (e.get("optional_next") or []):
                    if o not in valid_targets:
                        errors.append(f"alias {aid}: unresolved optional_next={o!r}")
                ap = ROOT / "aliases" / str(aid) / "ALIAS.md"
                if not ap.is_file():
                    errors.append(f"missing canonical alias file: aliases/{aid}/ALIAS.md")
                    continue
                raw = ap.read_bytes()
                if len(raw) > 2560:
                    errors.append(f"alias {aid}/ALIAS.md exceeds 2.5 KB ({len(raw)} bytes)")
                text = raw.decode("utf-8", errors="replace")
                if re.search(r"!\s*`", text):
                    errors.append(f"alias {aid}/ALIAS.md contains ! shell block")
                if "$0" in text or "$1" in text:
                    errors.append(f"alias {aid}/ALIAS.md uses positional arg ($0/$1)")
                afm, _ = frontmatter(ap)
                extra_keys = set(afm or {}) - allowed_alias_keys
                if extra_keys:
                    errors.append(f"alias {aid}/ALIAS.md non-portable frontmatter keys: {sorted(extra_keys)}")
                if afm.get("name") != aid or not alias_name_re.match(str(afm.get("name", ""))):
                    errors.append(f"alias {aid}/ALIAS.md invalid name: {afm.get('name')!r}")
                adesc = afm.get("description")
                if not isinstance(adesc, str) or not (1 <= len(adesc) <= 100):
                    errors.append(f"alias {aid}/ALIAS.md description must be 1..100 chars")
            # Parity check: handoff.py ALIAS_PROGRESSION == aliases/manifest.json
            hp_text = (ROOT / "scripts/handoff.py").read_text(encoding="utf-8")
            m_blk = re.search(r"# BEGIN GENERATED ALIAS_PROGRESSION\n(.*?)# END GENERATED ALIAS_PROGRESSION", hp_text, re.DOTALL)
            if not m_blk:
                errors.append("scripts/handoff.py missing GENERATED ALIAS_PROGRESSION markers")
            else:
                m_dict = re.search(r"ALIAS_PROGRESSION\s*=\s*(\{.*\})", m_blk.group(1), re.DOTALL)
                if not m_dict:
                    errors.append("scripts/handoff.py ALIAS_PROGRESSION dict literal not found")
                else:
                    actual_prog = ast.literal_eval(m_dict.group(1))
                    expected_prog = {e["id"]: (e["phase"], e["next_full"], e["next_fast"]) for e in a_entries}
                    if actual_prog != expected_prog:
                        errors.append("scripts/handoff.py ALIAS_PROGRESSION out of sync with aliases/manifest.json (run export_harnesses.py --sync-handoff)")
            # Check that every skill referenced by compiled aliases exists in skill-tiers.json 'standard'
            std_set = set(tiers.get("standard", []))
            alias_skill_re = re.compile(r"\.agents/skills/([a-z0-9-]+)/SKILL\.md")
            missing_in_std = set()
            for e in a_entries:
                ap = ROOT / "aliases" / str(e["id"]) / "ALIAS.md"
                if ap.is_file():
                    for ref_sk in alias_skill_re.findall(ap.read_text(encoding="utf-8")):
                        if ref_sk in skill_names and ref_sk not in std_set:
                            missing_in_std.add(f"{e['id']}:{ref_sk}")
            if missing_in_std:
                errors.append(f"skill-tiers.json standard missing alias-referenced skills: {sorted(missing_in_std)}")
        except Exception as exc:
            errors.append(f"aliases validation error: {exc}")

    harnesses_path = ROOT / "data/harnesses.json"
    if not harnesses_path.is_file():
        errors.append("missing data/harnesses.json")
    else:
        try:
            hdata = json.loads(harnesses_path.read_text(encoding="utf-8"))
            req_h = {"skills_dir", "commands_dir", "command_format", "arg_placeholder", "invocation_prefix", "legacy_commands_dir", "legacy_max_chars", "confidence", "notes"}
            valid_fmts = {"skill", "markdown", "toml", "prompt-md", "none"}
            for grp, exp_conf in (("first_class", "verified"), ("additional", "best-effort")):
                for hk, hv in (hdata.get(grp) or {}).items():
                    if not (req_h <= set(hv)):
                        errors.append(f"harnesses.json {grp}.{hk} missing keys {sorted(req_h - set(hv))}")
                    if hv.get("command_format") not in valid_fmts:
                        errors.append(f"harnesses.json {grp}.{hk} invalid command_format {hv.get('command_format')!r}")
                    if hv.get("confidence") != exp_conf:
                        errors.append(f"harnesses.json {grp}.{hk} confidence must be {exp_conf!r}")
        except Exception as exc:
            errors.append(f"data/harnesses.json parse error: {exc}")

    print(f"VALIDATE_SKILLS: skills={len(skill_names)} own_skills={len(own_skill_names)} agents={len(agent_files)} egm_subagents={len(egm_files)} commands={len(cmd_files)} aliases={alias_count} profiles={len(profiles)} workflows={len(workflows)} tiers={len(tiers.get('core', []))}/{len(tiers.get('standard', []))} desc_gt_500={desc_gt_500} portability_errors={portability_errors} errors={len(errors)} warnings={len(warnings)}")
    for w in warnings:
        print("  WARN:", w)
    for e in errors:
        print("  FAIL:", e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
