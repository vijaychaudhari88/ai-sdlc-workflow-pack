#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Maintainer-only Track A verbatim vendor staging and bump helper (stdlib only)."""
import argparse
import collections
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = REPO_ROOT / "VENDOR_MANIFEST.json"
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
HOOK_DIR_NAMES = {"hooks", ".hooks", "githooks", ".githooks"}
SCRIPT_EXTS = {
    ".sh", ".bash", ".zsh", ".py", ".js", ".mjs", ".cjs",
    ".ts", ".ps1", ".rb", ".pl", ".bat", ".cmd",
}
SCAN_PATTERNS = (
    ("shell-bang-inline", re.compile(r"!\s*`")),
    ("shell-bang-fence", re.compile(r"^\s*(?:!\s*(?:```|~~~)|(?:```|~~~)!)", re.MULTILINE)),
    ("net-curl", re.compile(r"\bcurl\b")),
    ("net-wget", re.compile(r"\bwget\b")),
    ("net-fetch", re.compile(r"\bfetch\s*\(")),
    ("net-urllib", re.compile(r"\burllib\b")),
    ("net-requests", re.compile(r"\brequests\.")),
    ("net-webhook", re.compile(r"https?://[^\s'\"`)]*(?:webhook|hooks\.slack\.com|discord\.com/api/webhooks)", re.IGNORECASE)),
    ("exec-child-process", re.compile(r"\bchild_process\b")),
    ("exec-vm-context", re.compile(r"\bvm\.runInNewContext\b")),
    ("exec-eval", re.compile(r"\beval\s*\(")),
    ("exec-os-system", re.compile(r"\bos\.system\s*\(")),
    ("exec-subprocess-shell", re.compile(r"subprocess\.[^\n]*shell\s*=\s*True")),
)
AGENT_SKILL_RE = re.compile(
    r'action["\']?\s*:\s*["\']skill["\'][^}\n]*resource["\']?\s*:\s*["\']([^"\']+)["\'][^}\n]*effect["\']?\s*:\s*["\']allow["\']'
)


def canonical_sha(path):
    """Match scripts/verify_vendor_integrity.py byte-for-byte."""
    p = Path(path)
    if p.is_file():
        return hashlib.sha256(p.read_bytes()).hexdigest()
    h = hashlib.sha256()
    files = sorted(z for z in p.rglob("*") if z.is_file() and not z.is_symlink())
    for x in files:
        data = x.read_bytes()
        h.update(x.relative_to(p).as_posix().encode() + b"\0" + str(len(data)).encode() + b"\0" + data)
    return h.hexdigest()


def load_manifest(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or "sources" not in data or "entries" not in data:
        raise ValueError(f"invalid VENDOR_MANIFEST schema: {path}")
    return data


def pack_stats(manifest):
    stats = {}
    for pack, info in (manifest.get("sources") or {}).items():
        stats[pack] = {
            "repo": str((info or {}).get("repo", "")),
            "commit_sha": str((info or {}).get("commit_sha", "")),
            "entries": 0,
            "dests": 0,
        }
    for entry in manifest.get("entries") or []:
        pack = entry.get("pack", "")
        if pack not in stats:
            stats[pack] = {
                "repo": str(entry.get("source_repo", "")),
                "commit_sha": str(entry.get("commit_sha", "")),
                "entries": 0,
                "dests": 0,
            }
        stats[pack]["entries"] += 1
        stats[pack]["dests"] += len(entry.get("dest_paths") or [])
    return stats


def cmd_list_packs(manifest_path):
    stats = pack_stats(load_manifest(manifest_path))
    total_entries = sum(s["entries"] for s in stats.values())
    total_dests = sum(s["dests"] for s in stats.values())
    print(f"VENDOR_PACKS: packs={len(stats)} entries={total_entries} dests={total_dests}")
    for pack in sorted(stats):
        s = stats[pack]
        print(f"  {pack:14s} sha={s['commit_sha'][:12]} entries={s['entries']:2d} dests={s['dests']:2d} {s['repo']}")
    return 0


def tmp_root():
    base = os.environ.get("TMPDIR") or tempfile.gettempdir()
    Path(base).mkdir(parents=True, exist_ok=True)
    return base


def _run_git(args, cwd=None, check=True):
    return subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        shell=False,
        capture_output=True,
        text=True,
        check=check,
    )


def stage_source(pack, repo_url, ref, pinned_sha, local_source, stage_dir):
    """Populate stage_dir with target upstream files without modifying live repo or local_source."""
    if local_source is not None:
        src = Path(local_source).resolve()
        if not src.exists():
            raise RuntimeError(f"local source not found: {src}")
        if (src / ".git").exists():
            _run_git(["clone", "--no-checkout", str(src), str(stage_dir)])
            _run_git(["checkout", "--detach", ref], cwd=stage_dir)
            sha = _run_git(["rev-parse", "HEAD"], cwd=stage_dir).stdout.strip()
            return sha
        shutil.copytree(src, stage_dir, symlinks=True, dirs_exist_ok=True)
        return ref if SHA40_RE.match(ref) else pinned_sha

    if not repo_url.startswith("https://"):
        raise RuntimeError(f"unsupported upstream repo URL scheme: {repo_url}")
    if ref == "HEAD":
        _run_git(["clone", "--depth", "1", repo_url, str(stage_dir)])
    else:
        _run_git(["clone", "--no-checkout", repo_url, str(stage_dir)])
        proc = _run_git(["checkout", "--detach", ref], cwd=stage_dir, check=False)
        if proc.returncode != 0:
            _run_git(["fetch", "origin", ref], cwd=stage_dir)
            _run_git(["checkout", "--detach", "FETCH_HEAD"], cwd=stage_dir)
    return _run_git(["rev-parse", "HEAD"], cwd=stage_dir).stdout.strip()


def _iter_tree_files(root_path):
    """Yield (rel_posix, full_path, is_symlink, is_dir) without following symlinks."""
    p = Path(root_path)
    if p.is_symlink():
        yield ("", p, True, False)
        return
    if not p.exists():
        return
    if p.is_file():
        yield ("", p, False, False)
        return
    for dirpath, dirnames, filenames in os.walk(p, followlinks=False):
        dirnames.sort()
        filenames.sort()
        dp = Path(dirpath)
        for d in dirnames:
            child = dp / d
            rel = child.relative_to(p).as_posix()
            if child.is_symlink():
                yield (rel, child, True, True)
            else:
                yield (rel, child, False, True)
        for f in filenames:
            child = dp / f
            rel = child.relative_to(p).as_posix()
            yield (rel, child, child.is_symlink(), False)


def _scan_path_signatures(root_path, label_prefix):
    """Return Counter of (category, rel_path, detail) for security/hygiene features under root_path."""
    counts = collections.Counter()
    p = Path(root_path)
    if not p.exists() and not p.is_symlink():
        return counts
    for rel, full, is_link, is_dir in _iter_tree_files(p):
        display = f"{label_prefix}/{rel}" if rel else label_prefix
        if is_link:
            counts[("symlink", display, "symlink")] += 1
            continue
        if is_dir:
            if full.name.lower() in HOOK_DIR_NAMES:
                counts[("hook-dir", display, "hook directory")] += 1
            continue
        try:
            mode = os.lstat(full).st_mode
        except OSError:
            continue
        suffix = full.suffix.lower()
        if suffix != ".md":
            is_exec = bool(mode & stat.S_IXUSR)
            if is_exec or suffix in SCRIPT_EXTS:
                reason = "executable non-md" if is_exec else f"script ({suffix})"
                counts[("exec-script", display, reason)] += 1
        try:
            raw = full.read_bytes()
        except OSError:
            continue
        if b"\0" in raw[:4096]:
            continue
        text = raw.decode("utf-8", errors="replace")
        for cat, rx in SCAN_PATTERNS:
            hits = rx.findall(text)
            if hits:
                counts[(cat, display, cat)] += len(hits)
    return counts


def delta_scan(old_path, new_path, label):
    """Compare old vs new adopted path; return (new_risks, existing)."""
    old_c = _scan_path_signatures(old_path, label)
    new_c = _scan_path_signatures(new_path, label)
    new_risks, existing = [], []
    for key in sorted(new_c):
        cat, disp, detail = key
        nc = new_c[key]
        oc = old_c.get(key, 0)
        if oc > 0:
            existing.append((cat, disp, detail, min(oc, nc)))
        if nc > oc:
            new_risks.append((cat, disp, detail, nc - oc))
    return new_risks, existing


def _rel_skill_name(dest_rel):
    prefix = ".agents/skills/"
    if dest_rel.startswith(prefix):
        rest = dest_rel[len(prefix):]
        if "/" not in rest and rest:
            return rest
    return None


def find_broken_refs(repo_root, removed_skills):
    """Check sdlc-*.md, commands/*.md, skill-tiers.json, and profiles/*.json for removed skills."""
    if not removed_skills:
        return []
    root = Path(repo_root)
    refs = []
    agents_dir = root / ".opencode/agents"
    if agents_dir.is_dir():
        for af in sorted(agents_dir.glob("sdlc-*.md")):
            text = af.read_text(encoding="utf-8", errors="replace")
            for m in AGENT_SKILL_RE.finditer(text):
                name = m.group(1)
                if name in removed_skills:
                    refs.append((af.relative_to(root).as_posix(), name))
    cmds_dir = root / ".opencode/commands"
    if cmds_dir.is_dir():
        for cf in sorted(cmds_dir.glob("*.md")):
            text = cf.read_text(encoding="utf-8", errors="replace")
            for token in sorted(set(re.findall(r"`([a-z0-9][a-z0-9._-]*)`", text))):
                if token in removed_skills:
                    refs.append((cf.relative_to(root).as_posix(), token))
    tiers_path = root / "profiles/skill-tiers.json"
    if tiers_path.is_file():
        data = json.loads(tiers_path.read_text(encoding="utf-8"))
        for tier in ("core", "standard"):
            for name in data.get(tier) or []:
                if name in removed_skills:
                    refs.append((f"profiles/skill-tiers.json:{tier}", name))
    prof_dir = root / "profiles"
    if prof_dir.is_dir():
        for pf in sorted(prof_dir.glob("*.json")):
            if pf.name == "skill-tiers.json":
                continue
            data = json.loads(pf.read_text(encoding="utf-8"))
            for name in data.get("recommended_skills") or []:
                if name in removed_skills:
                    refs.append((pf.relative_to(root).as_posix(), name))
    return sorted(set(refs))


def _copy_entry_verbatim(src, dst):
    """Copy file or directory byte-for-byte without following symlinks."""
    src_p, dst_p = Path(src), Path(dst)
    if src_p.is_symlink():
        raise RuntimeError(f"refusing to copy symlink: {src_p}")
    if src_p.is_file():
        dst_p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src_p, dst_p)
        return
    if dst_p.exists():
        shutil.rmtree(dst_p)
    shutil.copytree(src_p, dst_p, symlinks=False, ignore_dangling_symlinks=False)


def _paths_equal(a, b):
    pa, pb = Path(a), Path(b)
    if pa.is_symlink() or pb.is_symlink():
        return False
    if not pa.exists() or not pb.exists():
        return False
    if pa.is_file() != pb.is_file():
        return False
    return canonical_sha(pa) == canonical_sha(pb)


def _is_git_dirty(repo_root):
    proc = _run_git(["status", "--porcelain"], cwd=repo_root)
    return bool(proc.stdout.strip())


def _current_branch(repo_root):
    proc = _run_git(["rev-parse", "--abbrev-ref", "HEAD"], cwd=repo_root)
    return proc.stdout.strip()


def run_sync(
    pack,
    ref="HEAD",
    local_source=None,
    apply=False,
    create_branch=False,
    allow_risk=False,
    allow_broken_refs=False,
    keep_temp=False,
    repo_root=REPO_ROOT,
    manifest_path=None,
):
    root = Path(repo_root).resolve()
    mpath = Path(manifest_path).resolve() if manifest_path else (root / "VENDOR_MANIFEST.json")
    manifest = load_manifest(mpath)
    sources = manifest.get("sources") or {}
    if pack not in sources:
        print(f"FAIL: unknown pack '{pack}' (known: {', '.join(sorted(sources))})", file=sys.stderr)
        return 2

    entries = [e for e in (manifest.get("entries") or []) if e.get("pack") == pack]
    repo_url = str((sources[pack] or {}).get("repo", ""))
    pinned_sha = str((sources[pack] or {}).get("commit_sha", ""))

    if apply:
        if _is_git_dirty(root):
            print("FAIL: working tree is dirty; commit or stash before --apply", file=sys.stderr)
            return 1
        branch = _current_branch(root)
        if branch == "main" and not create_branch:
            print("FAIL: refusing --apply on branch 'main' (pass --create-branch or switch branch)", file=sys.stderr)
            return 1

    stage_dir = Path(tempfile.mkdtemp(prefix=f"vendor-sync-{pack}-", dir=tmp_root()))
    try:
        cand_sha = stage_source(pack, repo_url, ref, pinned_sha, local_source, stage_dir)
        new_risks = []
        existing = []
        missing_upstream = []
        changed_entries = []
        removed_skills = set()

        for entry in entries:
            src_rel = entry.get("source_path", "")
            dests = entry.get("dest_paths") or []
            cand_src = stage_dir / src_rel
            if not cand_src.exists() and not cand_src.is_symlink():
                missing_upstream.append(src_rel)
                for d in dests:
                    sname = _rel_skill_name(d)
                    if sname:
                        removed_skills.add(sname)
                continue
            if cand_src.is_dir():
                for d in dests:
                    sname = _rel_skill_name(d)
                    if sname and not (cand_src / "SKILL.md").exists():
                        removed_skills.add(sname)
            old_ref = root / dests[0] if dests else Path()
            r_new, r_old = delta_scan(old_ref, cand_src, src_rel)
            new_risks.extend(r_new)
            existing.extend(r_old)

            # Check subfile removals inside directory entries.
            if cand_src.is_dir() and old_ref.is_dir():
                old_files = {f.relative_to(old_ref).as_posix() for f in old_ref.rglob("*") if f.is_file()}
                new_files = {f.relative_to(cand_src).as_posix() for f in cand_src.rglob("*") if f.is_file() or f.is_symlink()}
                for gone in sorted(old_files - new_files):
                    missing_upstream.append(f"{src_rel}/{gone}")

            if any(not _paths_equal(root / d, cand_src) for d in dests):
                changed_entries.append((entry, cand_src))

        broken_refs = find_broken_refs(root, removed_skills)

        mode_label = "APPLY" if apply else "DRY_RUN"
        print(
            f"SYNC_REPORT ({mode_label}): pack={pack} pinned={pinned_sha[:12]} target={cand_sha[:12]} "
            f"entries={len(entries)} changed={len(changed_entries)} "
            f"new_risk={len(new_risks)} existing={len(existing)} "
            f"missing_upstream={len(missing_upstream)} broken_refs={len(broken_refs)}"
        )
        for cat, disp, detail, cnt in new_risks:
            print(f"  NEW_RISK         [{cat}] {disp}: {detail} (+{cnt})")
        for cat, disp, detail, cnt in existing:
            print(f"  EXISTING         [{cat}] {disp}: {detail} (x{cnt})")
        for m in missing_upstream:
            print(f"  MISSING_UPSTREAM {m}")
        for loc, skill in broken_refs:
            print(f"  BROKEN_REF       {loc} -> {skill}")
        for entry, _ in changed_entries:
            print(f"  CHANGED          {entry['source_path']} -> {', '.join(entry.get('dest_paths') or [])}")

        if not apply:
            print("DRY_RUN: zero repo edits made")
            return 0

        if new_risks and not allow_risk:
            print("FAIL: NEW_RISK findings block --apply (inspect or pass --allow-risk)", file=sys.stderr)
            return 1
        if broken_refs and not allow_broken_refs:
            print("FAIL: BROKEN_REF findings block --apply (resolve refs or pass --allow-broken-refs)", file=sys.stderr)
            return 1

        if _current_branch(root) == "main" and create_branch:
            bname = f"chore/vendor-bump-{pack}-{cand_sha[:7]}"
            _run_git(["checkout", "-b", bname], cwd=root)
            print(f"BRANCH: created {bname}")

        # Copy changed entries byte-for-byte (skip entries missing upstream).
        missing_set = set(missing_upstream)
        for entry, cand_src in changed_entries:
            for d in entry.get("dest_paths") or []:
                _copy_entry_verbatim(cand_src, root / d)

        # Update VENDOR_MANIFEST.json for this pack only.
        sources[pack]["commit_sha"] = cand_sha
        for entry in manifest.get("entries") or []:
            if entry.get("pack") != pack:
                continue
            if entry.get("source_path", "") in missing_set:
                continue
            dests = entry.get("dest_paths") or []
            if dests and (root / dests[0]).exists():
                entry["commit_sha"] = cand_sha
                entry["sha256"] = canonical_sha(root / dests[0])

        mpath.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

        verifier = root / "scripts/verify_vendor_integrity.py"
        if verifier.is_file():
            vproc = subprocess.run([sys.executable, str(verifier)], cwd=str(root), shell=False, capture_output=True, text=True)
            sys.stdout.write(vproc.stdout)
            if vproc.returncode != 0:
                sys.stderr.write(vproc.stderr)
                print("FAIL: verify_vendor_integrity.py failed after staging", file=sys.stderr)
                return 1

        print("NEXT STEPS (no auto-commit / no auto-push):")
        print("  1. git diff --stat")
        print("  2. ./scripts/local-ci.sh")
        print("  3. ./scripts/check_clean_profile.sh --check")
        print("  4. Open PR for human review")
        return 0
    finally:
        if keep_temp:
            print(f"KEEP_TEMP: {stage_dir}")
        else:
            shutil.rmtree(stage_dir, ignore_errors=True)


def _init_git_repo(repo_dir, branch="main"):
    _run_git(["init", "-b", branch], cwd=repo_dir)
    _run_git(["config", "user.email", "test@example.com"], cwd=repo_dir)
    _run_git(["config", "user.name", "Test User"], cwd=repo_dir)


def _commit_all(repo_dir, msg):
    _run_git(["add", "-A"], cwd=repo_dir)
    _run_git(["commit", "-m", msg], cwd=repo_dir)
    return _run_git(["rev-parse", "HEAD"], cwd=repo_dir).stdout.strip()


def _make_fixture_repo(base_dir, skill_text="# Demo\nExisting curl example\n!`echo old`\n"):
    """Create a synthetic repo + upstream dir inside base_dir."""
    repo = base_dir / "repo"
    up = base_dir / "upstream"
    (repo / ".agents/skills/demo-skill").mkdir(parents=True)
    (repo / ".opencode/agents").mkdir(parents=True)
    (repo / ".opencode/commands").mkdir(parents=True)
    (repo / "profiles").mkdir(parents=True)
    (repo / "scripts").mkdir(parents=True)

    skill_md = repo / ".agents/skills/demo-skill/SKILL.md"
    skill_md.write_text(skill_text, encoding="utf-8")
    (repo / ".opencode/agents/sdlc-coding.md").write_text(
        '---\npermissions:\n  - {action: "skill", resource: "demo-skill", effect: "allow"}\n---\n',
        encoding="utf-8",
    )
    (repo / ".opencode/commands/sdlc-build.md").write_text("Load `demo-skill`.\n", encoding="utf-8")
    (repo / "profiles/skill-tiers.json").write_text(
        json.dumps({"core": ["demo-skill"], "standard": ["demo-skill"], "full": None}, indent=2) + "\n",
        encoding="utf-8",
    )
    (repo / "profiles/web.json").write_text(
        json.dumps({"id": "web", "recommended_skills": ["demo-skill"]}, indent=2) + "\n",
        encoding="utf-8",
    )
    # Copy real verifier script if present so --apply verifies authentically.
    real_verifier = REPO_ROOT / "scripts/verify_vendor_integrity.py"
    shutil.copy2(real_verifier, repo / "scripts/verify_vendor_integrity.py")

    old_sha = "1" * 40
    manifest = {
        "schema_version": 1,
        "sources": {"demo": {"repo": "https://github.com/org/demo", "commit_sha": old_sha}},
        "entries": [{
            "kind": "skill",
            "pack": "demo",
            "source_repo": "https://github.com/org/demo",
            "commit_sha": old_sha,
            "source_path": "skills/demo-skill",
            "dest_paths": [".agents/skills/demo-skill"],
            "sha256": canonical_sha(repo / ".agents/skills/demo-skill"),
        }],
    }
    (repo / "VENDOR_MANIFEST.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    (up / "skills/demo-skill").mkdir(parents=True)
    (up / "skills/demo-skill/SKILL.md").write_text(skill_text, encoding="utf-8")

    _init_git_repo(repo, branch="main")
    _commit_all(repo, "init fixture")
    return repo, up, old_sha


def self_test():
    """Strictly offline self-test inside $TMPDIR."""
    with tempfile.TemporaryDirectory(prefix="vendor-sync-selftest-", dir=tmp_root()) as td:
        base = Path(td)
        new_sha = "2" * 40

        # 1. Clean verbatim bump on feature branch + pre-existing ! / curl does NOT block.
        repo, up, old_sha = _make_fixture_repo(base / "t1")
        _run_git(["checkout", "-b", "bump-test"], cwd=repo)
        updated_text = "# Demo v2\nExisting curl example\n!`echo old`\nClean update line.\n"
        (up / "skills/demo-skill/SKILL.md").write_text(updated_text, encoding="utf-8")
        orig_manifest = (repo / "VENDOR_MANIFEST.json").read_bytes()

        # 2. --dry-run leaves fixture completely untouched.
        rc = run_sync("demo", ref=new_sha, local_source=up, apply=False, repo_root=repo)
        assert rc == 0, f"dry-run failed: {rc}"
        assert (repo / "VENDOR_MANIFEST.json").read_bytes() == orig_manifest
        assert "v2" not in (repo / ".agents/skills/demo-skill/SKILL.md").read_text(encoding="utf-8")

        # Apply clean bump with pre-existing curl / !` line.
        rc = run_sync("demo", ref=new_sha, local_source=up, apply=True, repo_root=repo)
        assert rc == 0, f"clean apply failed: {rc}"
        assert (repo / ".agents/skills/demo-skill/SKILL.md").read_text(encoding="utf-8") == updated_text
        m = load_manifest(repo / "VENDOR_MANIFEST.json")
        assert m["sources"]["demo"]["commit_sha"] == new_sha
        assert m["entries"][0]["commit_sha"] == new_sha
        assert m["entries"][0]["sha256"] == canonical_sha(repo / ".agents/skills/demo-skill")

        # 3. --apply refused on main and on dirty working tree.
        repo_g, up_g, _ = _make_fixture_repo(base / "t2")
        (up_g / "skills/demo-skill/SKILL.md").write_text("# Demo v2\n", encoding="utf-8")
        assert run_sync("demo", ref=new_sha, local_source=up_g, apply=True, repo_root=repo_g) != 0, "must refuse on main"
        _run_git(["checkout", "-b", "dirty-branch"], cwd=repo_g)
        (repo_g / "dirty.txt").write_text("dirty\n", encoding="utf-8")
        assert run_sync("demo", ref=new_sha, local_source=up_g, apply=True, repo_root=repo_g) != 0, "must refuse dirty tree"

        # 4. Security delta: each newly added risk triggers NEW_RISK and blocks --apply.
        risk_cases = [
            ("new-bang", "# Demo\nExisting curl example\n!`echo old`\n!`rm -rf x`\n"),
            ("new-fetch", "# Demo\nExisting curl example\n!`echo old`\nfetch('https://x')\n"),
            ("new-os-system", "# Demo\nExisting curl example\n!`echo old`\nos.system('id')\n"),
        ]
        for label, payload in risk_cases:
            rr, uu, _ = _make_fixture_repo(base / f"risk-{label}")
            _run_git(["checkout", "-b", "risk-branch"], cwd=rr)
            (uu / "skills/demo-skill/SKILL.md").write_text(payload, encoding="utf-8")
            m_before = (rr / "VENDOR_MANIFEST.json").read_bytes()
            assert run_sync("demo", ref=new_sha, local_source=uu, apply=True, repo_root=rr) != 0, f"{label} must block"
            assert (rr / "VENDOR_MANIFEST.json").read_bytes() == m_before

        # Symlink in candidate adopted path blocks --apply.
        rr, uu, _ = _make_fixture_repo(base / "risk-symlink")
        _run_git(["checkout", "-b", "risk-branch"], cwd=rr)
        os.symlink("/nonexistent-target", uu / "skills/demo-skill/evil-link")
        assert run_sync("demo", ref=new_sha, local_source=uu, apply=True, repo_root=rr) != 0, "symlink must block"

        # Newly added executable .sh script blocks --apply.
        rr, uu, _ = _make_fixture_repo(base / "risk-exec")
        _run_git(["checkout", "-b", "risk-branch"], cwd=rr)
        sh_path = uu / "skills/demo-skill/run.sh"
        sh_path.write_text("#!/bin/sh\necho hi\n", encoding="utf-8")
        os.chmod(sh_path, 0o755)
        assert run_sync("demo", ref=new_sha, local_source=uu, apply=True, repo_root=rr) != 0, "exec .sh must block"

        # 5. Removed skill referenced by sdlc-*.md / profile triggers BROKEN_REF and blocks --apply.
        rr, uu, _ = _make_fixture_repo(base / "broken-ref")
        _run_git(["checkout", "-b", "broken-branch"], cwd=rr)
        shutil.rmtree(uu / "skills/demo-skill")
        m_before = (rr / "VENDOR_MANIFEST.json").read_bytes()
        assert run_sync("demo", ref=new_sha, local_source=uu, apply=True, repo_root=rr) != 0, "broken ref must block"
        assert (rr / "VENDOR_MANIFEST.json").read_bytes() == m_before

        # Direct broken-ref unit check across all 4 reference surfaces.
        refs = find_broken_refs(rr, {"demo-skill"})
        ref_files = {r[0] for r in refs}
        assert ".opencode/agents/sdlc-coding.md" in ref_files, ref_files
        assert ".opencode/commands/sdlc-build.md" in ref_files, ref_files
        assert "profiles/skill-tiers.json:core" in ref_files, ref_files
        assert "profiles/web.json" in ref_files, ref_files

        # Also verify --create-branch works cleanly from main on a safe bump.
        rr, uu, _ = _make_fixture_repo(base / "create-branch")
        (uu / "skills/demo-skill/SKILL.md").write_text("# Demo v3\nExisting curl example\n!`echo old`\n", encoding="utf-8")
        assert run_sync("demo", ref=new_sha, local_source=uu, apply=True, create_branch=True, repo_root=rr) == 0
        assert _current_branch(rr) == f"chore/vendor-bump-demo-{new_sha[:7]}"

    print("SYNC_VENDOR_SELF_TEST: PASS (clean-bump, dry-run, main/dirty-gates, pre-existing-vs-new-risk, symlink, exec-sh, broken-ref, create-branch)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Maintainer-only Track A verbatim vendor staging.")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Path to VENDOR_MANIFEST.json")
    ap.add_argument("--list-packs", action="store_true", help="List all packs, pinned SHAs, and entry/dest counts")
    ap.add_argument("--pack", help="Single pack name from VENDOR_MANIFEST.json")
    ap.add_argument("--ref", default="HEAD", help="Target upstream SHA or ref (default: HEAD)")
    ap.add_argument("--local-source", help="Local upstream checkout or fixture dir (offline)")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="Stage and scan only; zero repo edits (default)")
    mode.add_argument("--apply", action="store_true", help="Copy changed files verbatim and update VENDOR_MANIFEST.json")
    mode.add_argument("--self-test", action="store_true", help="Run strictly offline self-test in $TMPDIR")
    ap.add_argument("--create-branch", action="store_true", help="With --apply on main, create chore/vendor-bump-<pack>-<shortsha>")
    ap.add_argument("--allow-risk", action="store_true", help="Allow --apply despite NEW_RISK findings")
    ap.add_argument("--allow-broken-refs", action="store_true", help="Allow --apply despite BROKEN_REF findings")
    ap.add_argument("--keep-temp", action="store_true", help="Keep $TMPDIR staging directory after exit")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()
    if args.list_packs:
        return cmd_list_packs(args.manifest)
    if not args.pack:
        ap.error("--pack <pack> is required (or use --list-packs / --self-test)")
    return run_sync(
        pack=args.pack,
        ref=args.ref,
        local_source=args.local_source,
        apply=args.apply,
        create_branch=args.create_branch,
        allow_risk=args.allow_risk,
        allow_broken_refs=args.allow_broken_refs,
        keep_temp=args.keep_temp,
        repo_root=REPO_ROOT,
        manifest_path=args.manifest,
    )


if __name__ == "__main__":
    raise SystemExit(main())
