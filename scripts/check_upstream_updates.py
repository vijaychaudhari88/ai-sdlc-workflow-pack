#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Maintainer-only zero-clone checker for pinned sources in VENDOR_MANIFEST.json."""
import argparse, json, os, re, subprocess, sys, urllib.error, urllib.request
from pathlib import Path

DEFAULT_MANIFEST = Path(__file__).resolve().parent.parent / "VENDOR_MANIFEST.json"
GH_REPO_RE = re.compile(r"^https://github\.com/([^/\s]+)/([^/\s]+?)(?:\.git)?/?$")
SHA_RE = re.compile(r"^[0-9a-f]{7,40}$")
TIMEOUT_SEC = 15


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
            "pack": pack,
            "repo": str((sources.get(pack) or {}).get("repo", "")),
            "pinned_sha": str((sources.get(pack) or {}).get("commit_sha", "")),
            "adopted_paths": sorted(set(grouped.get(pack, []))),
        }
        for pack in sorted(set(sources) | set(grouped))
    ]


def parse_github_slug(repo_url):
    m = GH_REPO_RE.match(repo_url.strip())
    return f"{m.group(1)}/{m.group(2)}" if m else None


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


def run_check(sources, online=False, remote_fn=ls_remote_head, compare_fn=github_compare_files):
    lines = [f"UPSTREAM CHECK (mode={'online' if online else 'offline'}, sources={len(sources)})"]
    for src in sources:
        pack, repo, pinned, adopted = src["pack"], src["repo"], src["pinned_sha"], src["adopted_paths"]
        if not online:
            lines.append(f"  {pack:12s} {format_sha_diff(pinned)} adopted={len(adopted):3d} {repo}")
            continue
        remote, err = remote_fn(repo)
        status = format_sha_diff(pinned, remote, err)
        lines.append(f"  {pack:12s} {status} adopted={len(adopted):3d} {repo}")
        slug = parse_github_slug(repo) if (remote and status.startswith("UPDATE_AVAILABLE")) else None
        if not slug:
            continue
        changed, cerr = compare_fn(slug, pinned, remote)
        if cerr:
            lines.append(f"    compare: {cerr}")
            continue
        hits = filter_adopted_changes(changed or [], adopted)
        lines.append(f"    changed={len(changed or [])} adopted_hits={len(hits)}")
        lines.extend(f"      - {h}" for h in hits[:10])
        if len(hits) > 10:
            lines.append(f"      - ... (+{len(hits) - 10} more)")
    return "\n".join(lines)


def self_test():
    import tempfile
    mock = {
        "schema_version": 1,
        "sources": {
            "alpha": {"repo": "https://github.com/org/alpha.git", "commit_sha": "1111111222222233333334444444555555566666"},
            "beta": {"repo": "https://github.com/org/beta", "commit_sha": "aaaaaaa000000000000000000000000000000000"},
        },
        "entries": [
            {"pack": "alpha", "source_path": "skills/foo/SKILL.md"},
            {"pack": "alpha", "source_path": "agents/bar"},
            {"pack": "alpha", "source_path": "skills/foo/SKILL.md"},
        ],
    }
    with tempfile.TemporaryDirectory() as td:
        mp = Path(td) / "VENDOR_MANIFEST.json"
        mp.write_text(json.dumps(mock), encoding="utf-8")
        srcs = load_manifest(mp)
    assert len(srcs) == 2 and srcs[0]["pack"] == "alpha" and len(srcs[0]["adopted_paths"]) == 2
    assert parse_github_slug(srcs[0]["repo"]) == "org/alpha" and parse_github_slug("file:///x") is None
    assert format_sha_diff("11111112222222") == "OFFLINE pinned=1111111"
    assert format_sha_diff("1111111", "11111119999999") == "UP_TO_DATE 1111111"
    assert format_sha_diff("1111111", "99999998888888") == "UPDATE_AVAILABLE 1111111 -> 9999999"
    hits = filter_adopted_changes(["skills/foo/SKILL.md", "agents/bar/x.md", "agents/barista/y.md", "README.md"], srcs[0]["adopted_paths"])
    assert hits == ["agents/bar/x.md", "skills/foo/SKILL.md"], hits
    out = run_check(
        srcs, online=True,
        remote_fn=lambda r: ("99999998888888", None) if "alpha" in r else (None, "offline"),
        compare_fn=lambda *_: (["skills/foo/SKILL.md", "docs/ignore.md"], None),
    )
    assert "UPDATE_AVAILABLE 1111111 -> 9999999" in out and "adopted_hits=1" in out and "ERROR (aaaaaaa" in out
    print("SELF_TEST: PASS (5 checks)")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Maintainer-only VENDOR_MANIFEST.json upstream checker.")
    ap.add_argument("--manifest", default=str(DEFAULT_MANIFEST), help="Path to VENDOR_MANIFEST.json")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--offline", "--dry-run", dest="offline", action="store_true", help="Read manifest only (default, zero network)")
    mode.add_argument("--online", action="store_true", help="Opt-in git ls-remote + optional GitHub compare check")
    ap.add_argument("--self-test", action="store_true", help="Run offline unit self-test")
    args = ap.parse_args(argv)
    if args.self_test:
        return self_test()
    manifest_path = Path(args.manifest)
    if not manifest_path.is_file():
        print(f"FAIL: manifest not found: {manifest_path}", file=sys.stderr)
        return 1
    print(run_check(load_manifest(manifest_path), online=args.online))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
