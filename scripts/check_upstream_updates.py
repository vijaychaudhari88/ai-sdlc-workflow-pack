#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Maintainer-only dual-track checker for VENDOR_MANIFEST.json and DISTILL_MANIFEST.json."""
import argparse, json, os, re, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MANIFEST = REPO_ROOT / "VENDOR_MANIFEST.json"
DEFAULT_DISTILL = REPO_ROOT / "DISTILL_MANIFEST.json"
GH_REPO_RE = re.compile(r"^https://github\.com/([^/\s]+)/([^/\s]+?)(?:\.git)?/?$")
SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
ISO_DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIMEOUT_SEC = 15
VALID_MODES = {"adapted-code", "concept-rewrite", "micro-rule"}
VALID_TRACKS = {"verbatim", "distilled", "all"}
TRIAGE_OPTIONS = ["AMEND", "SKIP", "RETIRE", "BUMP-SHA-ONLY"]
REQUIRED_DISTILL_FIELDS = (
    "id", "mode", "source_repo", "source_sha", "source_paths", "target_files",
    "max_lines", "what_taken", "why_taken", "what_skipped", "update_policy", "last_reviewed",
)


def load_manifest(path):
    """Parse VENDOR_MANIFEST.json into sorted source dicts with adopted paths."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    sources, grouped = data.get("sources") or {}, {k: [] for k in (data.get("sources") or {})}
    for entry in data.get("entries") or []:
        pack, src_path = entry.get("pack", ""), entry.get("source_path", "")
        if pack and src_path:
            grouped.setdefault(pack, []).append(src_path)
    return [
        {
            "id": pack,
            "pack": pack,
            "source_repo": str((sources.get(pack) or {}).get("repo", "")),
            "repo": str((sources.get(pack) or {}).get("repo", "")),
            "source_sha": str((sources.get(pack) or {}).get("commit_sha", "")),
            "pinned_sha": str((sources.get(pack) or {}).get("commit_sha", "")),
            "source_paths": sorted(set(grouped.get(pack, []))),
            "adopted_paths": sorted(set(grouped.get(pack, []))),
        }
        for pack in sorted(set(sources) | set(grouped))
    ]


def load_distill_manifest(path):
    """Parse DISTILL_MANIFEST.json entries list."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if data.get("schema_version") != 1 or not isinstance(data.get("distillations"), list):
        raise ValueError("DISTILL_MANIFEST.json must have schema_version=1 and list 'distillations'")
    return data["distillations"]


def validate_distill_entries(entries, repo_root=REPO_ROOT):
    """Validate DISTILL_MANIFEST.json schema, target existence, and max_lines caps."""
    root = Path(repo_root).resolve()
    errors, seen_ids = [], set()
    for idx, e in enumerate(entries):
        label = str(e.get("id") or f"entry[{idx}]") if isinstance(e, dict) else f"entry[{idx}]"
        if not isinstance(e, dict):
            errors.append(f"{label}: entry must be an object")
            continue
        missing = [k for k in REQUIRED_DISTILL_FIELDS if k not in e]
        if missing:
            errors.append(f"{label}: missing required field(s): {', '.join(missing)}")
            continue
        eid = e["id"]
        if not isinstance(eid, str) or not eid.strip():
            errors.append(f"{label}: 'id' must be a non-empty string")
        elif eid in seen_ids:
            errors.append(f"{eid}: duplicate id")
        else:
            seen_ids.add(eid)
        if e["mode"] not in VALID_MODES:
            errors.append(f"{label}: invalid mode {e['mode']!r}")
        if not isinstance(e["source_repo"], str) or not e["source_repo"].startswith("https://"):
            errors.append(f"{label}: 'source_repo' must be an https:// URL")
        if not isinstance(e["source_sha"], str) or not SHA40_RE.match(e["source_sha"]):
            errors.append(f"{label}: 'source_sha' must be a 40-char lowercase hex SHA")
        if e["update_policy"] != "human-triage":
            errors.append(f"{label}: 'update_policy' must be 'human-triage'")
        if not isinstance(e["last_reviewed"], str) or not ISO_DATE_RE.match(e["last_reviewed"]):
            errors.append(f"{label}: 'last_reviewed' must be YYYY-MM-DD")
        if not isinstance(e["why_taken"], str) or not e["why_taken"].strip():
            errors.append(f"{label}: 'why_taken' must be a non-empty string")
        for lk in ("source_paths", "target_files", "what_taken", "what_skipped"):
            val = e[lk]
            if not isinstance(val, list) or not val or not all(isinstance(x, str) and x.strip() for x in val):
                errors.append(f"{label}: '{lk}' must be a non-empty list of strings")
        if not isinstance(e["max_lines"], dict):
            errors.append(f"{label}: 'max_lines' must be an object")
            continue
        target_files = e["target_files"] if isinstance(e["target_files"], list) else []
        for tf in target_files:
            if not isinstance(tf, str) or not tf.strip():
                continue
            tp = (root / tf).resolve()
            if root not in tp.parents:
                errors.append(f"{label}: target file escapes repo root: {tf}")
            elif not tp.is_file():
                errors.append(f"{label}: missing target file: {tf}")
        for tf, cap in e["max_lines"].items():
            if not isinstance(cap, int) or isinstance(cap, bool) or cap <= 0:
                errors.append(f"{label}: invalid max_lines cap for {tf}: {cap!r}")
                continue
            if tf not in target_files:
                errors.append(f"{label}: max_lines path not listed in target_files: {tf}")
                continue
            tp = (root / tf).resolve()
            if tp.is_file():
                n_lines = len(tp.read_text(encoding="utf-8", errors="replace").splitlines())
                if n_lines > cap:
                    errors.append(f"{label}: {tf} exceeds max_lines ({n_lines} > {cap})")
    return errors


def parse_github_slug(repo_url):
    m = GH_REPO_RE.match(repo_url.strip())
    return f"{m.group(1)}/{m.group(2)}" if m else None


def norm_repo_key(repo_url):
    slug = parse_github_slug(repo_url)
    return slug.lower() if slug else repo_url.strip().rstrip("/")


def format_sha_diff(pinned_sha, remote_sha=None, error=None):
    p = pinned_sha[:7] if pinned_sha else "unknown"
    if error:
        return f"ERROR ({p} vs ?): {error}"
    if not remote_sha:
        return f"OFFLINE pinned={p}"
    if remote_sha.startswith(pinned_sha) or pinned_sha.startswith(remote_sha):
        return f"UP_TO_DATE {p}"
    return f"UPDATE_AVAILABLE {p} -> {remote_sha[:7]}"


def filter_adopted_changes(changed_files, adopted_paths):
    """Return changed upstream paths matching an adopted file or directory prefix."""
    prefixes = [p.rstrip("/") for p in adopted_paths if p]
    return sorted({
        path for path in changed_files
        if any(path.strip("/") == pref or path.strip("/").startswith(pref + "/") for pref in prefixes)
    })


def ls_remote_head(repo_url, timeout=TIMEOUT_SEC):
    if not repo_url.startswith("https://"):
        return None, f"unsupported repo URL scheme: {repo_url}"
    try:
        proc = subprocess.run(
            ["git", "ls-remote", repo_url, "HEAD"],
            shell=False, capture_output=True, text=True, timeout=timeout, check=False,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, str(exc)
    if proc.returncode != 0:
        lines = (proc.stderr or proc.stdout).strip().splitlines()
        return None, lines[0] if lines else f"git ls-remote exit {proc.returncode}"
    sha = proc.stdout.strip().split()[0] if proc.stdout.strip() else ""
    return (sha, None) if SHA_RE.match(sha) else (None, f"unexpected ls-remote output: {proc.stdout.strip()[:60]}")


def github_compare_files(slug, pinned_sha, remote_sha, timeout=TIMEOUT_SEC):
    url = f"https://api.github.com/repos/{slug}/compare/{pinned_sha}...{remote_sha}"
    headers = {"Accept": "application/vnd.github+json", "User-Agent": "ai-sdlc-upstream-check"}
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        headers["Authorization"] = f"Bearer {token}"
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return None, "GitHub API rate-limited (HTTP 403)" if exc.code == 403 else f"GitHub API HTTP {exc.code}"
    except (urllib.error.URLError, TimeoutError, ValueError, OSError) as exc:
        return None, f"compare unavailable: {exc}"
    return [f.get("filename", "") for f in payload.get("files", []) if f.get("filename")], None


def evaluate_entries(verbatim_srcs, distilled_entries, track="all", online=False,
                     remote_fn=ls_remote_head, compare_fn=github_compare_files):
    """Evaluate selected tracks, deduping ls-remote HEAD once per unique repo URL."""
    v_items = verbatim_srcs if track in ("verbatim", "all") else []
    d_items = distilled_entries if track in ("distilled", "all") else []
    remote_cache, compare_cache = {}, {}

    def get_remote(repo):
        key = norm_repo_key(repo)
        if key not in remote_cache:
            remote_cache[key] = remote_fn(repo)
        return remote_cache[key]

    def get_compare(slug, pinned, remote):
        key = (slug, pinned, remote)
        if key not in compare_cache:
            compare_cache[key] = compare_fn(slug, pinned, remote)
        return compare_cache[key]

    def eval_one(entry, kind):
        repo = entry["source_repo"]
        pinned = entry["source_sha"]
        watched = entry["source_paths"]
        rec = {
            "id": entry["id"],
            "source_repo": repo,
            "pinned_sha": pinned,
            "remote_sha": None,
            "status": "OFFLINE",
            "watched_count": len(watched),
            "changed_count": 0,
            "changed_paths": [],
            "error": None,
        }
        if kind == "distilled":
            rec.update({
                "mode": entry["mode"],
                "target_files": entry["target_files"],
                "what_taken": entry["what_taken"],
                "why_taken": entry["why_taken"],
                "what_skipped": entry["what_skipped"],
                "triage_options": list(TRIAGE_OPTIONS),
            })
        if not online:
            return rec
        remote, err = get_remote(repo)
        rec["remote_sha"] = remote
        if err or not remote:
            rec["status"] = "SOURCE_MISSING_OR_RATE_LIMITED"
            rec["error"] = err or "missing remote SHA"
            return rec
        if remote.startswith(pinned) or pinned.startswith(remote):
            rec["status"] = "UP_TO_DATE"
            return rec
        slug = parse_github_slug(repo)
        if not slug:
            rec["status"] = "SOURCE_MISSING_OR_RATE_LIMITED"
            rec["error"] = "non-GitHub URL; compare unavailable"
            return rec
        changed, cerr = get_compare(slug, pinned, remote)
        if cerr:
            rec["status"] = "SOURCE_MISSING_OR_RATE_LIMITED"
            rec["error"] = cerr
            return rec
        hits = filter_adopted_changes(changed or [], watched)
        rec["changed_count"] = len(changed or [])
        rec["changed_paths"] = hits
        rec["status"] = "DRIFT_RELEVANT" if hits else "IRRELEVANT_CHANGE"
        return rec

    v_res = [eval_one(e, "verbatim") for e in v_items]
    d_res = [eval_one(e, "distilled") for e in d_items]
    drift_found = any(
        r["status"] in ("DRIFT_RELEVANT", "SOURCE_MISSING_OR_RATE_LIMITED")
        for r in v_res + d_res
    )
    return {
        "schema": "upstream-watch/v1",
        "mode": "online" if online else "offline",
        "track": track,
        "drift_found": drift_found,
        "verbatim": v_res,
        "distilled": d_res,
    }


def format_report_text(report):
    lines = [
        f"UPSTREAM CHECK (mode={report['mode']}, track={report['track']}, "
        f"verbatim={len(report['verbatim'])}, distilled={len(report['distilled'])}, "
        f"drift_found={str(report['drift_found']).lower()})"
    ]
    if report["verbatim"]:
        lines.append("Track A (verbatim):")
        for r in report["verbatim"]:
            p = r["pinned_sha"][:7]
            rem = f" -> {r['remote_sha'][:7]}" if r["remote_sha"] and r["remote_sha"][:7] != p else ""
            lines.append(f"  {r['id']:26s} {r['status']:30s} {p}{rem} watched={r['watched_count']:3d} {r['source_repo']}")
            if r["error"]:
                lines.append(f"    error: {r['error']}")
            elif r["changed_paths"]:
                lines.extend(f"    - {h}" for h in r["changed_paths"][:10])
                if len(r["changed_paths"]) > 10:
                    lines.append(f"    - ... (+{len(r['changed_paths']) - 10} more)")
    if report["distilled"]:
        lines.append("Track B (distilled):")
        for r in report["distilled"]:
            p = r["pinned_sha"][:7]
            rem = f" -> {r['remote_sha'][:7]}" if r["remote_sha"] and r["remote_sha"][:7] != p else ""
            lines.append(f"  {r['id']:26s} {r['status']:30s} {p}{rem} targets={len(r['target_files'])}")
            if r["error"]:
                lines.append(f"    error: {r['error']}")
            elif r["status"] == "DRIFT_RELEVANT":
                lines.append(f"    what_taken: {'; '.join(r['what_taken'])}")
                lines.append(f"    why_taken: {r['why_taken']}")
                lines.append(f"    what_skipped: {'; '.join(r['what_skipped'])}")
                lines.append(f"    changed_paths: {', '.join(r['changed_paths'])}")
                lines.append(f"    triage: {' | '.join(r['triage_options'])}")
    return "\n".join(lines)


def _cell(text):
    return str(text).replace("|", "\\|").replace("\n", " ").strip()


def format_provenance_table(entries, repo_root=REPO_ROOT):
    root = Path(repo_root).resolve()
    rows = [
        "| ID | Source @ SHA | Target(s) | What Taken | Why Taken | Skipped | Lines/Cap |",
        "| --- | --- | --- | --- | --- | --- | --- |",
    ]
    for e in entries:
        slug = parse_github_slug(e["source_repo"]) or e["source_repo"]
        src = f"{slug} @ `{e['source_sha'][:7]}`"
        targets = ", ".join(f"`{t}`" for t in e["target_files"])
        cap_parts = []
        for t in e["target_files"]:
            tp = root / t
            n = len(tp.read_text(encoding="utf-8", errors="replace").splitlines()) if tp.is_file() else "?"
            cap = e["max_lines"].get(t)
            cap_parts.append(f"`{n}/{cap}`" if cap else f"`{n}/-`")
        rows.append(
            f"| `{_cell(e['id'])}` | {_cell(src)} | {_cell(targets)} | "
            f"{_cell('; '.join(e['what_taken']))} | {_cell(e['why_taken'])} | "
            f"{_cell('; '.join(e['what_skipped']))} | {_cell(', '.join(cap_parts))} |"
        )
    return "\n".join(rows)


def self_test():
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "docs").mkdir()
        (root / "docs/a.md").write_text("line1\nline2\n", encoding="utf-8")
        (root / "docs/b.md").write_text("l1\nl2\nl3\nl4\n", encoding="utf-8")
        sha1 = "1111111222222233333334444444555555566666"
        sha2 = "2222222222222233333334444444555555566666"
        sha3 = "3333333222222233333334444444555555566666"
        sha4 = "4444444222222233333334444444555555566666"
        base = {
            "id": "ok-a",
            "mode": "concept-rewrite",
            "source_repo": "https://github.com/org/shared",
            "source_sha": sha1,
            "source_paths": ["skills/a.md"],
            "target_files": ["docs/a.md"],
            "max_lines": {"docs/a.md": 5},
            "what_taken": ["rule A"],
            "why_taken": "Closes gap A.",
            "what_skipped": ["bloat A"],
            "update_policy": "human-triage",
            "last_reviewed": "2026-12-27",
        }
        assert validate_distill_entries([base], root) == []
        bad_why = dict(base, id="no-why"); bad_why.pop("why_taken")
        assert any("why_taken" in err for err in validate_distill_entries([bad_why], root))
        bad_file = dict(base, id="no-file", target_files=["docs/missing.md"], max_lines={})
        assert any("missing target file" in err for err in validate_distill_entries([bad_file], root))
        bad_cap = dict(base, id="over-cap", target_files=["docs/b.md"], max_lines={"docs/b.md": 3})
        assert any("exceeds max_lines" in err for err in validate_distill_entries([bad_cap], root))

        v_srcs = [{
            "id": "shared-v", "pack": "shared-v",
            "source_repo": "https://github.com/org/shared.git", "repo": "https://github.com/org/shared.git",
            "source_sha": sha1, "pinned_sha": sha1,
            "source_paths": ["skills/v.md"], "adopted_paths": ["skills/v.md"],
        }]
        d_entries = [
            base,
            dict(base, id="drift-b", source_paths=["skills/b.md"]),
            dict(base, id="irrel-c", source_repo="https://github.com/org/irrel", source_sha=sha2, source_paths=["skills/c.md"]),
            dict(base, id="uptodate-d", source_repo="https://github.com/org/same", source_sha=sha3, source_paths=["skills/d.md"]),
            dict(base, id="err-e", source_repo="https://github.com/org/fail", source_sha=sha4, source_paths=["skills/e.md"]),
        ]
        remote_calls = []

        def fake_remote(url):
            remote_calls.append(url)
            if "shared" in url:
                return "9999999888888877777776666666555555544444", None
            if "irrel" in url:
                return "8888888888888877777776666666555555544444", None
            if "same" in url:
                return sha3, None
            return None, "rate limited"

        def fake_compare(slug, pinned, remote):
            if slug == "org/shared":
                return ["skills/b.md", "docs/readme.md"], None
            return ["README.md"], None

        rep = evaluate_entries(v_srcs, d_entries, track="all", online=True,
                               remote_fn=fake_remote, compare_fn=fake_compare)
        assert len([u for u in remote_calls if "shared" in u]) == 1, remote_calls
        statuses = {r["id"]: r["status"] for r in rep["distilled"]}
        assert statuses["ok-a"] == "IRRELEVANT_CHANGE", statuses
        assert statuses["drift-b"] == "DRIFT_RELEVANT", statuses
        assert statuses["irrel-c"] == "IRRELEVANT_CHANGE", statuses
        assert statuses["uptodate-d"] == "UP_TO_DATE", statuses
        assert statuses["err-e"] == "SOURCE_MISSING_OR_RATE_LIMITED", statuses
        assert rep["drift_found"] is True
        assert rep["schema"] == "upstream-watch/v1"
        tbl = format_provenance_table([base], root)
        assert "| ID | Source @ SHA |" in tbl and "`ok-a`" in tbl and "`2/5`" in tbl
        txt = format_report_text(rep)
        assert "why_taken: Closes gap A." in txt and "BUMP-SHA-ONLY" in txt
        assert format_sha_diff("1111111", "11111119999999") == "UP_TO_DATE 1111111"
        assert filter_adopted_changes(["agents/bar/x.md", "agents/barista/y.md"], ["agents/bar"]) == ["agents/bar/x.md"]
    print("SELF_TEST: PASS (schema, dedupe, 4 statuses, provenance, json)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Maintainer-only dual-track upstream checker.")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Path to VENDOR_MANIFEST.json")
    ap.add_argument("--distill-manifest", default=str(DEFAULT_DISTILL), help="Path to DISTILL_MANIFEST.json")
    ap.add_argument("--track", choices=sorted(VALID_TRACKS), default="all", help="Track to check")
    ap.add_argument("--json", action="store_true", help="Emit machine-readable JSON")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--offline", "--dry-run", dest="offline", action="store_true", help="Validate & list offline (default)")
    mode.add_argument("--online", action="store_true", help="Opt-in git ls-remote + GitHub compare check")
    mode.add_argument("--provenance", action="store_true", help="Print Markdown provenance table from DISTILL_MANIFEST.json")
    mode.add_argument("--self-test", action="store_true", help="Run offline unit self-test")
    args = ap.parse_args(argv)

    if args.self_test:
        return self_test()

    v_srcs, d_entries, val_errors = [], [], []
    if args.track in ("verbatim", "all") and not args.provenance:
        mp = Path(args.manifest)
        if not mp.is_file():
            print(f"FAIL: manifest not found: {mp}", file=sys.stderr)
            return 1
        v_srcs = load_manifest(mp)
    if args.track in ("distilled", "all") or args.provenance:
        dp = Path(args.distill_manifest)
        if not dp.is_file():
            print(f"FAIL: distill manifest not found: {dp}", file=sys.stderr)
            return 1
        try:
            d_entries = load_distill_manifest(dp)
        except ValueError as exc:
            print(f"FAIL: {exc}", file=sys.stderr)
            return 1
        val_errors = validate_distill_entries(d_entries, REPO_ROOT)
        if val_errors:
            print(f"FAIL: DISTILL_MANIFEST validation failed ({len(val_errors)} error(s)):", file=sys.stderr)
            for err in val_errors:
                print(f"  - {err}", file=sys.stderr)
            return 1

    if args.provenance:
        print(format_provenance_table(d_entries, REPO_ROOT))
        return 0

    report = evaluate_entries(v_srcs, d_entries, track=args.track, online=args.online)
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(format_report_text(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
