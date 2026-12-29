#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Branch-scoped handoff baton for multi-harness and worktree workflows."""
import argparse
import datetime
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

DEFAULT_STATE_DIR = ".sdlc-state"
SAFE_BRANCH_RE = re.compile(r"[^A-Za-z0-9._-]+")
HEX_SHA_RE = re.compile(r"^[0-9a-fA-F]{7,40}$")


def now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def iso_utc(dt):
    return dt.isoformat(timespec="seconds")


def parse_iso(val):
    if not val:
        return None
    try:
        dt = datetime.datetime.fromisoformat(str(val))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=datetime.timezone.utc)
        return dt
    except ValueError:
        return None


def run_git(cwd, args):
    try:
        return subprocess.run(
            ["git", "-C", str(cwd), *args],
            capture_output=True, text=True, check=False,
        )
    except FileNotFoundError:
        return None


def sanitize_branch(name):
    cleaned = SAFE_BRANCH_RE.sub("-", name.strip()).strip(".-")
    return cleaned or "branch"


def detect_git_state(cwd, state_dir=DEFAULT_STATE_DIR):
    res = run_git(cwd, ["rev-parse", "--abbrev-ref", "HEAD"])
    if res is None or res.returncode != 0:
        return "no-git", False, None
    branch = res.stdout.strip()
    dirty_res = run_git(cwd, ["status", "--porcelain"])
    # Ignore the baton state directory itself so an untracked baton doesn't block handoffs.
    ignore_prefixes = [DEFAULT_STATE_DIR]
    sdir_p = Path(state_dir)
    if not sdir_p.is_absolute():
        norm = sdir_p.as_posix().rstrip("/").lstrip("./")
        if norm and norm not in ignore_prefixes:
            ignore_prefixes.append(norm)
    dirty = False
    if dirty_res and dirty_res.returncode == 0:
        for line in dirty_res.stdout.splitlines():
            if len(line) < 4:
                continue
            entry = line[3:].strip().strip('"').rstrip("/")
            if any(entry == pref or entry.startswith(pref + "/") for pref in ignore_prefixes):
                continue
            dirty = True
            break
    if branch == "HEAD":
        sha_res = run_git(cwd, ["rev-parse", "--short", "HEAD"])
        sha = sha_res.stdout.strip() if (sha_res and sha_res.returncode == 0) else "unknown"
        if not HEX_SHA_RE.match(sha):
            sha = sanitize_branch(sha)
        return f"detached-{sha}", dirty, f"HEAD@{sha}"
    return sanitize_branch(branch), dirty, branch


def assert_no_symlink_chain(base, rel):
    cur = Path(base)
    if cur.is_symlink():
        raise RuntimeError(f"refusing symlink state directory: {cur}")
    for seg in Path(rel).parts:
        cur = cur / seg
        if cur.is_symlink():
            raise RuntimeError(f"refusing symlink baton path: {cur}")


def state_path_for(cwd, state_dir, branch_key):
    sdir = Path(state_dir)
    if not sdir.is_absolute():
        sdir = Path(cwd) / sdir
    return sdir, sdir / f"{branch_key}.json"


def read_baton(sdir, path):
    assert_no_symlink_chain(sdir, path.name)
    if not path.exists():
        return None
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(path), flags)
    with os.fdopen(fd, "r", encoding="utf-8") as fh:
        return json.load(fh)


def atomic_write_json(sdir, path, data):
    assert_no_symlink_chain(sdir, path.name)
    sdir.mkdir(parents=True, exist_ok=True)
    assert_no_symlink_chain(sdir, path.name)
    payload = (json.dumps(data, indent=2) + "\n").encode("utf-8")
    tmp_name = f".{path.name}.tmp-{os.getpid()}-{os.urandom(4).hex()}"
    tmp_path = sdir / tmp_name
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(str(tmp_path), flags, 0o600)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        assert_no_symlink_chain(sdir, path.name)
        os.replace(str(tmp_path), str(path))
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def claim_status(baton, now):
    if not baton or not baton.get("holder"):
        return False, None, None
    claimed = parse_iso(baton.get("claimed_at"))
    expires = parse_iso(baton.get("expires_at"))
    age_s = int((now - claimed).total_seconds()) if claimed else None
    active = bool(expires is None or expires > now)
    return active, age_s, (int((expires - now).total_seconds()) if expires else None)


def emit(data, json_out, lines):
    if json_out:
        print(json.dumps(data, indent=2))
    else:
        for line in lines:
            print(line)


def cmd_claim(args, cwd):
    branch_key, dirty, raw_branch = detect_git_state(cwd, args.state_dir)
    sdir, bpath = state_path_for(cwd, args.state_dir, branch_key)
    now = now_utc()
    try:
        baton = read_baton(sdir, bpath) or {}
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    active, age_s, _ = claim_status(baton, now)
    holder = baton.get("holder")
    if active and holder != args.agent and not args.force:
        msg = f"REFUSED: branch {branch_key} is claimed by {holder} (age={age_s}s); pass --force to override"
        emit({"ok": False, "error": msg, "branch": branch_key, "holder": holder}, args.json, [msg])
        return 3
    if dirty and not args.force:
        msg = f"REFUSED: working tree is dirty on {branch_key}; commit/stash or pass --force"
        emit({"ok": False, "error": msg, "branch": branch_key, "dirty": True}, args.json, [msg])
        return 3

    ttl = max(1, int(args.ttl_minutes))
    expires = now + datetime.timedelta(minutes=ttl)
    updated = {
        "schema_version": 1,
        "branch": branch_key,
        "git_branch": raw_branch,
        "holder": args.agent,
        "claimed_at": iso_utc(now),
        "expires_at": iso_utc(expires),
        "ttl_minutes": ttl,
        "active_phase": args.phase if args.phase is not None else baton.get("active_phase"),
        "track": args.track if args.track is not None else baton.get("track"),
        "task": args.task if args.task is not None else baton.get("task"),
        "retry_round": int(baton.get("retry_round") or 0),
        "last_receipt": baton.get("last_receipt"),
        "fresh_review_required": bool(baton.get("fresh_review_required", False)),
        "next_command": baton.get("next_command"),
        "note": baton.get("note"),
        "updated_at": iso_utc(now),
    }
    try:
        atomic_write_json(sdir, bpath, updated)
    except (RuntimeError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    emit(
        {"ok": True, "action": "claim", "state_file": str(bpath), "baton": updated},
        args.json,
        [
            f"HANDOFF_CLAIM: branch={branch_key} holder={args.agent} "
            f"phase={updated['active_phase']} track={updated['track']} "
            f"retry_round={updated['retry_round']} ttl={ttl}m file={bpath}"
        ],
    )
    return 0


def cmd_release(args, cwd):
    branch_key, dirty, raw_branch = detect_git_state(cwd, args.state_dir)
    sdir, bpath = state_path_for(cwd, args.state_dir, branch_key)
    now = now_utc()
    try:
        baton = read_baton(sdir, bpath) or {}
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    active, age_s, _ = claim_status(baton, now)
    holder = baton.get("holder")
    if active and holder != args.agent and not args.force:
        msg = f"REFUSED: branch {branch_key} is claimed by {holder} (age={age_s}s); pass --force to release"
        emit({"ok": False, "error": msg, "branch": branch_key, "holder": holder}, args.json, [msg])
        return 3

    retry_round = args.retry_round if args.retry_round is not None else int(baton.get("retry_round") or 0)
    updated = {
        "schema_version": 1,
        "branch": branch_key,
        "git_branch": raw_branch,
        "holder": None,
        "last_agent": args.agent,
        "claimed_at": None,
        "expires_at": None,
        "ttl_minutes": None,
        "active_phase": args.phase if args.phase is not None else baton.get("active_phase"),
        "track": baton.get("track"),
        "task": baton.get("task"),
        "retry_round": retry_round,
        "last_receipt": args.receipt if args.receipt is not None else baton.get("last_receipt"),
        "fresh_review_required": bool(args.fresh_review or baton.get("fresh_review_required", False)),
        "next_command": args.next if args.next is not None else baton.get("next_command"),
        "note": args.note if args.note is not None else baton.get("note"),
        "updated_at": iso_utc(now),
    }
    try:
        atomic_write_json(sdir, bpath, updated)
    except (RuntimeError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    if dirty:
        print(f"WARN: working tree is dirty on {branch_key} (mid-WIP handoff allowed; incoming claim refuses dirty trees unless --force)", file=sys.stderr)
    emit(
        {"ok": True, "action": "release", "dirty": dirty, "state_file": str(bpath), "baton": updated},
        args.json,
        [
            f"HANDOFF_RELEASE: branch={branch_key} by={args.agent} "
            f"phase={updated['active_phase']} retry_round={retry_round} "
            f"fresh_review={updated['fresh_review_required']} file={bpath}"
        ],
    )
    return 0


def cmd_status(args, cwd):
    branch_key, dirty, raw_branch = detect_git_state(cwd, args.state_dir)
    sdir, bpath = state_path_for(cwd, args.state_dir, branch_key)
    now = now_utc()
    try:
        baton = read_baton(sdir, bpath)
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    active, age_s, remaining_s = claim_status(baton, now)
    data = {
        "branch": branch_key,
        "git_branch": raw_branch,
        "dirty": dirty,
        "state_file": str(bpath),
        "exists": baton is not None,
        "claim_active": active,
        "claim_age_seconds": age_s,
        "claim_remaining_seconds": remaining_s,
        "baton": baton,
    }
    if not baton:
        lines = [f"HANDOFF_STATUS: branch={branch_key} dirty={dirty} baton=none file={bpath}"]
    else:
        holder = baton.get("holder") or "none"
        state_lbl = "active" if active else ("expired" if baton.get("holder") else "released")
        lines = [
            f"HANDOFF_STATUS: branch={branch_key} dirty={dirty} claim={state_lbl} "
            f"holder={holder} age_s={age_s} rem_s={remaining_s}",
            f"  phase={baton.get('active_phase')} track={baton.get('track')} "
            f"task={baton.get('task')} retry_round={baton.get('retry_round', 0)} "
            f"fresh_review={baton.get('fresh_review_required', False)}",
            f"  receipt={baton.get('last_receipt')} next={baton.get('next_command')}",
        ]
        if baton.get("note"):
            lines.append(f"  note={baton.get('note')}")
    emit(data, args.json, lines)
    return 0


def cmd_clear(args, cwd):
    branch_key, _, _ = detect_git_state(cwd, args.state_dir)
    sdir, bpath = state_path_for(cwd, args.state_dir, branch_key)
    now = now_utc()
    try:
        baton = read_baton(sdir, bpath)
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    if baton is None:
        emit(
            {"ok": True, "action": "clear", "removed": False, "state_file": str(bpath)},
            args.json,
            [f"HANDOFF_CLEAR: branch={branch_key} nothing to remove"],
        )
        return 0

    active, age_s, _ = claim_status(baton, now)
    if active and not args.force:
        holder = baton.get("holder")
        msg = f"REFUSED: branch {branch_key} has active claim by {holder} (age={age_s}s); pass --force to clear"
        emit({"ok": False, "error": msg, "branch": branch_key, "holder": holder}, args.json, [msg])
        return 3

    try:
        assert_no_symlink_chain(sdir, bpath.name)
        bpath.unlink()
    except (RuntimeError, OSError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    emit(
        {"ok": True, "action": "clear", "removed": True, "state_file": str(bpath)},
        args.json,
        [f"HANDOFF_CLEAR: branch={branch_key} removed={bpath}"],
    )
    return 0


def run_self_test():
    def invoke(cwd, argv):
        return subprocess.run(
            [sys.executable, str(Path(__file__).resolve()), *argv],
            cwd=str(cwd), capture_output=True, text=True, check=False,
        )

    def git_ok(cwd, argv):
        r = subprocess.run(["git", "-C", str(cwd), *argv], capture_output=True, text=True, check=False)
        assert r.returncode == 0, f"git {argv} failed: {r.stderr}"
        return r.stdout.strip()

    tmp_base = os.environ.get("TMPDIR") or None
    with tempfile.TemporaryDirectory(prefix="handoff-selftest-", dir=tmp_base) as td:
        root = Path(td)
        # 1. Non-git repo
        nongit = root / "nongit"
        nongit.mkdir()
        r = invoke(nongit, ["claim", "--agent", "local:opencode", "--phase", "1", "--track", "fast"])
        assert r.returncode == 0, r.stderr
        assert (nongit / DEFAULT_STATE_DIR / "no-git.json").is_file()
        r = invoke(nongit, ["status", "--json"])
        assert r.returncode == 0, r.stderr
        st = json.loads(r.stdout)
        assert st["branch"] == "no-git" and st["claim_active"] is True

        # 2. Git repo: dirty refusal, claim, conflict, force, release, retry_round preservation, clear
        repo = root / "repo"
        repo.mkdir()
        git_ok(repo, ["init", "-b", "feat/step-29"])
        git_ok(repo, ["config", "user.email", "test@example.local"])
        git_ok(repo, ["config", "user.name", "Test"])
        (repo / "README.md").write_text("hi\n", encoding="utf-8")
        git_ok(repo, ["add", "README.md"])
        git_ok(repo, ["commit", "-m", "init"])

        (repo / "dirty.txt").write_text("dirty\n", encoding="utf-8")
        r = invoke(repo, ["claim", "--agent", "t3:codex"])
        assert r.returncode == 3, f"expected 3 on dirty tree, got {r.returncode}: {r.stdout} {r.stderr}"
        r = invoke(repo, ["claim", "--agent", "t3:codex", "--phase", "5", "--track", "full", "--task", "T-1", "--force"])
        assert r.returncode == 0, r.stderr
        (repo / "dirty.txt").unlink()

        # Foreign claim conflict -> exit 3
        r = invoke(repo, ["claim", "--agent", "orca:claude"])
        assert r.returncode == 3, f"expected 3 on conflict, got {r.returncode}"

        # Foreign clear refusal -> exit 3
        r = invoke(repo, ["clear"])
        assert r.returncode == 3, f"expected 3 on active clear, got {r.returncode}"

        # Release with retry-round 1 and receipt
        r = invoke(
            repo,
            ["release", "--agent", "t3:codex", "--phase", "6", "--retry-round", "1",
             "--receipt", "r.json", "--next", "/sdlc-test", "--fresh-review", "--note", "ci round 1"],
        )
        assert r.returncode == 0, r.stderr

        # Next agent claims and preserves retry_round=1
        r = invoke(repo, ["claim", "--agent", "antigem:dsh", "--state-dir", ".sdlc-state"])
        assert r.returncode == 0, f"{r.stdout} {r.stderr}"
        r = invoke(repo, ["status", "--json"])
        assert r.returncode == 0, r.stderr
        st = json.loads(r.stdout)
        assert st["branch"] == "feat-step-29"
        assert st["baton"]["retry_round"] == 1
        assert st["baton"]["fresh_review_required"] is True
        assert st["baton"]["last_receipt"] == "r.json"
        assert st["baton"]["next_command"] == "/sdlc-test"

        # Force takeover
        r = invoke(repo, ["claim", "--agent", "pi-roam:main", "--force"])
        assert r.returncode == 0, r.stderr
        r = invoke(repo, ["status", "--json"])
        assert json.loads(r.stdout)["baton"]["holder"] == "pi-roam:main"

        # Force clear
        r = invoke(repo, ["clear", "--force"])
        assert r.returncode == 0, r.stderr
        assert not (repo / DEFAULT_STATE_DIR / "feat-step-29.json").exists()

        # 3. Detached HEAD naming
        sha = git_ok(repo, ["rev-parse", "--short", "HEAD"])
        git_ok(repo, ["checkout", "--detach", "HEAD"])
        r = invoke(repo, ["status", "--json"])
        assert r.returncode == 0, r.stderr
        assert json.loads(r.stdout)["branch"] == f"detached-{sha}"

        # 4. Symlink refusal (outside target untouched)
        outside = root / "outside.txt"
        outside.write_text("KEEP", encoding="utf-8")
        sdir = repo / DEFAULT_STATE_DIR
        sdir.mkdir(exist_ok=True)
        sym = sdir / f"detached-{sha}.json"
        if hasattr(os, "symlink"):
            os.symlink(str(outside), str(sym))
            for argv in (
                ["claim", "--agent", "evil", "--force"],
                ["release", "--agent", "evil", "--force"],
                ["clear", "--force"],
                ["status", "--json"],
            ):
                r = invoke(repo, argv)
                assert r.returncode != 0, f"symlink not refused for {argv}"
            assert outside.read_text(encoding="utf-8") == "KEEP"
            sym.unlink()

    print("HANDOFF_SELF_TEST: PASS")
    return 0


def build_parser():
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--state-dir", default=DEFAULT_STATE_DIR, help="directory for branch baton files")
    common.add_argument("--json", action="store_true", help="emit JSON output")

    ap = argparse.ArgumentParser(description=__doc__, parents=[common])
    ap.add_argument("--self-test", action="store_true", help="run stdlib self-tests inside $TMPDIR")
    sub = ap.add_subparsers(dest="command")

    p_claim = sub.add_parser("claim", parents=[common], help="claim the current branch baton (refuses dirty tree; exit 3 unless --force)")
    p_claim.add_argument("--agent", required=True, help="freeform agent label (e.g., t3:codex)")
    p_claim.add_argument("--phase", type=int, choices=range(10), help="active SDLC phase (0-9)")
    p_claim.add_argument("--track", choices=("fast", "full"), help="workflow track")
    p_claim.add_argument("--task", help="task identifier")
    p_claim.add_argument("--ttl-minutes", type=int, default=120, help="claim TTL in minutes (default: 120)")
    p_claim.add_argument("--force", action="store_true", help="override dirty tree or foreign active claim")

    p_rel = sub.add_parser("release", parents=[common], help="release the current branch baton (warns on dirty tree; exit 0)")
    p_rel.add_argument("--agent", required=True, help="agent label releasing the baton")
    p_rel.add_argument("--phase", type=int, choices=range(10), help="handoff SDLC phase (0-9)")
    p_rel.add_argument("--retry-round", type=int, choices=(0, 1, 2), help="bounded auto-retry round (0-2)")
    p_rel.add_argument("--receipt", help="last verification receipt path")
    p_rel.add_argument("--next", help="next command for incoming agent")
    p_rel.add_argument("--fresh-review", action="store_true", help="require fresh-context review next")
    p_rel.add_argument("--note", help="brief handoff note")
    p_rel.add_argument("--force", action="store_true", help="release even if held by another agent")

    sub.add_parser("status", parents=[common], help="read-only baton status for current branch")

    p_clear = sub.add_parser("clear", parents=[common], help="remove current branch baton file")
    p_clear.add_argument("--force", action="store_true", help="remove even if an active claim exists")
    return ap


def main(argv=None):
    ap = build_parser()
    args = ap.parse_args(sys.argv[1:] if argv is None else argv)
    if args.self_test:
        return run_self_test()
    cwd = Path.cwd()
    if args.command == "claim":
        return cmd_claim(args, cwd)
    if args.command == "release":
        return cmd_release(args, cwd)
    if args.command == "status":
        return cmd_status(args, cwd)
    if args.command == "clear":
        return cmd_clear(args, cwd)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
