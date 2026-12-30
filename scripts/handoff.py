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
        "track": args.track if args.track is not None else baton.get("track"),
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


def _safe_read_text(path):
    try:
        if path.is_symlink() or not path.is_file():
            return ""
        return path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _md_files(directory):
    if not directory.is_dir() or directory.is_symlink():
        return []
    try:
        return sorted(p for p in directory.iterdir() if p.is_file() and p.suffix == ".md" and not p.is_symlink())
    except OSError:
        return []


def _receipt_status(cwd, last_receipt):
    if not last_receipt:
        return "missing"
    try:
        rp = Path(str(last_receipt))
        cwd_res = Path(cwd).resolve()
        if rp.is_absolute():
            rp_res = rp.resolve()
            try:
                rp_res.relative_to(cwd_res)
            except ValueError:
                return "external_unchecked"
            return "present" if rp_res.exists() else "missing"
        joined = (cwd_res / rp).resolve()
        try:
            joined.relative_to(cwd_res)
        except ValueError:
            return "external_unchecked"
        return "present" if joined.exists() else "missing"
    except (OSError, ValueError):
        return "external_unchecked"


PHASE_SLOTS = ("0", "1", "2", "3", "3b", "4", "5", "6", "7", "8", "9")
FAST_SKIP_SLOTS = frozenset({"0", "2", "3", "3b", "4", "9"})

PHASE_META = {
    "0": ("/sdlc-foundation", "/sdlc-tutor", "Maintainer / Tech lead", False,
          "Bootstrap AGENTS.md, CONSTRAINTS.md, and GLOSSARY.md for this repo."),
    "1": ("/sdlc-plan", "/sdlc-spike", "Product owner", False,
          "Triage and approve a scoped ticket under triage/*.md."),
    "2": ("/sdlc-spike", "/sdlc-design", "Dev / Tech lead", False,
          "Run a timeboxed disposable spike under spikes/ for risky unknowns."),
    "3": ("/sdlc-design", "/sdlc-statechart", "Tech lead", False,
          "Draft the design doc under docs/designs/*.md."),
    "3b": ("/sdlc-design-review", "/sdlc-statechart", "Tech lead", True,
           "Run zero-context design review (fresh session) on docs/designs/*.md."),
    "4": ("/sdlc-decompose", "/sdlc-design", "Dev / Tech lead", False,
          "Break the approved design into a task plan under plans/*.md."),
    "5": ("/sdlc-build", "/sdlc-test", "Auto retry", False,
          "Implement remaining tasks and clean up uncommitted changes."),
    "6": ("/sdlc-test", "/sdlc-verify-create", "Auto retry", False,
          "Run verification tests and record proof receipt under qa/*.json."),
    "7": ("/sdlc-review", "/sdlc-blast-radius", "Engineer (author != approver)", True,
          "Run fresh-session review and produce MERGE_EVIDENCE.md with verdict."),
    "8": ("/sdlc-deploy", "/sdlc-blast-radius", "Release manager", False,
          "Draft release plan under releases/*.md with rollout and rollback steps."),
    "9": ("/sdlc-operate", "/sdlc-feedback", "On-call / PO", False,
          "Monitor live operation, SLOs, and drift; route findings to /sdlc-feedback."),
}

COMMAND_TO_PHASE = {
    "/sdlc-foundation": "0",
    "/sdlc-plan": "1",
    "/sdlc-spike": "2",
    "/sdlc-design": "3",
    "/sdlc-design-review": "3b",
    "/sdlc-statechart": "3",
    "/sdlc-decompose": "4",
    "/sdlc-build": "5",
    "/sdlc-test": "6",
    "/sdlc-verify-create": "6",
    "/sdlc-verify-maintain": "6",
    "/sdlc-formal-create": "6",
    "/sdlc-formal-maintain": "6",
    "/sdlc-review": "7",
    "/sdlc-blast-radius": "7",
    "/sdlc-deploy": "8",
    "/sdlc-operate": "9",
    "/sdlc-feedback": "9",
}

DESIGN_REVIEW_RE = re.compile(
    r"(?im)(^#{1,6}\s+.*\b(review|egm|goldfish|critique|approved|review revisions)\b|\bstatus:\s*approved\b)"
)
TICKET_APPROVED_RE = re.compile(r"(?im)(\bstatus:\s*approved\b|\bapproved\b)")
MERGE_APPROVED_RE = re.compile(r"(?im)\bapprove[d]?\b")
UNCHECKED_TASK_RE = re.compile(r"(?m)^\s*-\s*\[\s\]\s+")


def _build_progress_strip(phase_key, track):
    active = str(phase_key) if phase_key is not None else "1"
    active_idx = PHASE_SLOTS.index(active) if active in PHASE_SLOTS else 0
    skip = FAST_SKIP_SLOTS if track == "fast" else frozenset()
    tokens = []
    for idx, slot in enumerate(PHASE_SLOTS):
        if slot in skip and slot != active:
            mark = "–"
        elif slot == active:
            mark = "▶"
        elif idx < active_idx and slot != "2":
            mark = "✓"
        else:
            mark = "·"
        tokens.append(f"{slot}{mark}")
    return "[" + " ".join(tokens) + "]"


def _detect_phase_heuristic(cwd, track, dirty, last_receipt, receipt_status):
    root = Path(cwd)
    # Phase 0 (full only)
    if track != "fast":
        missing_foundation = [f for f in ("AGENTS.md", "CONSTRAINTS.md", "GLOSSARY.md") if not (root / f).is_file()]
        if missing_foundation:
            return "0"
    # Phase 1
    triage_files = _md_files(root / "triage")
    has_approved_ticket = any(TICKET_APPROVED_RE.search(_safe_read_text(p)) for p in triage_files)
    if not has_approved_ticket:
        return "1"
    # Phases 3, 3b, 4 (full only)
    plan_files = _md_files(root / "plans")
    if track != "fast":
        design_files = _md_files(root / "docs" / "designs")
        if not design_files:
            return "3"
        has_design_review = any(DESIGN_REVIEW_RE.search(_safe_read_text(p)) for p in design_files)
        if not has_design_review:
            return "3b"
        non_delta_plans = [p for p in plan_files if not p.name.upper().startswith("SPEC-DELTA")]
        if not non_delta_plans:
            return "4"
    # Phase 5: dirty tree or unchecked tasks in plans/*.md
    has_unchecked = any(UNCHECKED_TASK_RE.search(_safe_read_text(p)) for p in plan_files)
    if dirty or has_unchecked:
        return "5"
    # Phase 6: missing receipt/proof
    qa_dir = root / "qa"
    has_qa_json = False
    if qa_dir.is_dir() and not qa_dir.is_symlink():
        try:
            has_qa_json = any(p.is_file() and p.suffix == ".json" and not p.is_symlink() for p in qa_dir.iterdir())
        except OSError:
            has_qa_json = False
    has_receipt = bool(last_receipt and receipt_status in ("present", "external_unchecked"))
    if not has_receipt and not has_qa_json:
        return "6"
    # Phase 7: proof exists, no MERGE_EVIDENCE.md with APPROVE marker
    merge_ev = root / "MERGE_EVIDENCE.md"
    has_merge_approve = merge_ev.is_file() and bool(MERGE_APPROVED_RE.search(_safe_read_text(merge_ev)))
    if not has_merge_approve:
        return "7"
    # Phase 8: no release plan under releases/*.md
    if not _md_files(root / "releases"):
        return "8"
    # Phase 9 (full only; fast ends at 8)
    return "8" if track == "fast" else "9"


def cmd_next(args, cwd):
    branch_key, dirty, _ = detect_git_state(cwd, args.state_dir)
    sdir, bpath = state_path_for(cwd, args.state_dir, branch_key)
    now = now_utc()
    try:
        baton = read_baton(sdir, bpath)
    except (RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1

    active_claim, _, _ = claim_status(baton, now)
    holder = baton.get("holder") if (baton and active_claim) else None
    warnings = []
    if holder:
        warnings.append(f"held by {holder}")

    track = (baton.get("track") if baton else None) or "full"
    if track not in ("fast", "full"):
        track = "full"
    max_retry = 1 if track == "fast" else 2
    retry_round = int((baton or {}).get("retry_round") or 0)
    last_receipt = (baton or {}).get("last_receipt")
    receipt_status = _receipt_status(cwd, last_receipt)

    baton_next = ((baton or {}).get("next_command") or "").strip()
    if baton and baton_next:
        source = "baton"
        next_command = baton_next
        raw_phase = baton.get("active_phase")
        phase_key = str(raw_phase) if raw_phase is not None else COMMAND_TO_PHASE.get(next_command.split()[0], "1")
        if phase_key not in PHASE_META:
            phase_key = COMMAND_TO_PHASE.get(next_command.split()[0], "1")
        _, opt_cmd, gate, meta_fresh, meta_prompt = PHASE_META[phase_key]
        fresh_session = bool(baton.get("fresh_review_required", False) or meta_fresh)
        resume_prompt = str(baton.get("note") or meta_prompt)
    else:
        source = "heuristic"
        phase_key = _detect_phase_heuristic(cwd, track, dirty, last_receipt, receipt_status)
        next_command, opt_cmd, gate, fresh_session, resume_prompt = PHASE_META[phase_key]
        if baton and baton.get("fresh_review_required"):
            fresh_session = True

    progress_strip = _build_progress_strip(phase_key, track)
    data = {
        "schema_version": 1,
        "source": source,
        "branch": branch_key,
        "track": track,
        "phase": phase_key,
        "next_command": next_command,
        "optional_command": opt_cmd,
        "gate": gate,
        "fresh_session": fresh_session,
        "retry_round": retry_round,
        "max_retry": max_retry,
        "progress_strip": progress_strip,
        "holder": holder,
        "receipt_status": receipt_status,
        "dirty": dirty,
        "resume_prompt": resume_prompt,
        "warnings": warnings,
    }
    lines = [
        f"Progress: {progress_strip} | Track: {track} | Retry: {retry_round}/{max_retry}",
        f"Source: {source} | Gate: {gate} | Fresh session: {'yes' if fresh_session else 'no'}",
        f"Reply:  1 = Continue → {next_command} (recommended)",
        f"        2 = Optional → {opt_cmd}",
        f"        3 = Explain  → /sdlc-tutor",
        f"Resume prompt: \"{resume_prompt}\"",
    ]
    if fresh_session:
        lines.append("Open a fresh chat/thread (ideally another harness/model) and paste: /sdlc continue")
    for w in warnings:
        lines.append(f"WARN: {w}")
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
                ["next", "--json"],
            ):
                r = invoke(repo, argv)
                assert r.returncode != 0, f"symlink not refused for {argv}"
            assert outside.read_text(encoding="utf-8") == "KEEP"
            sym.unlink()

        # 5. next subcommand: read-only, progressive heuristic, fast track, explicit baton override
        req_keys = {
            "schema_version", "source", "branch", "track", "phase", "next_command",
            "optional_command", "gate", "fresh_session", "retry_round", "max_retry",
            "progress_strip", "holder", "receipt_status", "dirty", "resume_prompt", "warnings",
        }
        prog = root / "prog"
        prog.mkdir()
        git_ok(prog, ["init", "-b", "main"])
        git_ok(prog, ["config", "user.email", "test@example.local"])
        git_ok(prog, ["config", "user.name", "Test"])

        def next_json(cwd_p):
            res = invoke(cwd_p, ["next", "--json"])
            assert res.returncode == 0, f"next --json failed: {res.stdout} {res.stderr}"
            d = json.loads(res.stdout)
            missing = req_keys - set(d.keys())
            assert not missing, f"missing keys in next --json: {missing}"
            return d

        def commit_all(cwd_p, msg):
            git_ok(cwd_p, ["add", "."])
            git_ok(cwd_p, ["commit", "-m", msg])

        # Empty repo -> Phase 0 and .sdlc-state/ NOT created
        d = next_json(prog)
        assert d["phase"] == "0" and d["next_command"] == "/sdlc-foundation" and d["source"] == "heuristic"
        assert not (prog / DEFAULT_STATE_DIR).exists(), "next must be read-only and never create .sdlc-state/"
        assert invoke(prog, ["next"]).returncode == 0

        # Add foundation files -> Phase 1
        for fn in ("AGENTS.md", "CONSTRAINTS.md", "GLOSSARY.md"):
            (prog / fn).write_text(f"# {fn}\n", encoding="utf-8")
        commit_all(prog, "foundation")
        assert next_json(prog)["phase"] == "1"

        # Approved ticket -> Phase 3
        (prog / "triage").mkdir()
        (prog / "triage" / "T-1.md").write_text("status: approved\n", encoding="utf-8")
        commit_all(prog, "ticket")
        assert next_json(prog)["phase"] == "3"

        # Design doc without review -> Phase 3b (fresh_session=True)
        (prog / "docs" / "designs").mkdir(parents=True)
        (prog / "docs" / "designs" / "d1.md").write_text("# Design\nDraft.\n", encoding="utf-8")
        commit_all(prog, "design")
        d = next_json(prog)
        assert d["phase"] == "3b" and d["fresh_session"] is True and d["next_command"] == "/sdlc-design-review"

        # Add review marker -> Phase 4
        (prog / "docs" / "designs" / "d1.md").write_text("# Design\n\n## Review Revisions\nDone.\n", encoding="utf-8")
        commit_all(prog, "design reviewed")
        assert next_json(prog)["phase"] == "4"

        # Plan with unchecked task -> Phase 5
        (prog / "plans").mkdir()
        (prog / "plans" / "p1.md").write_text("- [ ] task 1\n", encoding="utf-8")
        commit_all(prog, "plan unchecked")
        assert next_json(prog)["phase"] == "5"

        # Check off task, dirty file -> Phase 5
        (prog / "plans" / "p1.md").write_text("- [x] task 1\n", encoding="utf-8")
        commit_all(prog, "plan done")
        (prog / "wip.txt").write_text("wip\n", encoding="utf-8")
        assert next_json(prog)["phase"] == "5"
        (prog / "wip.txt").unlink()

        # Clean tree, no proof -> Phase 6
        assert next_json(prog)["phase"] == "6"

        # Proof present -> Phase 7 (fresh_session=True)
        (prog / "qa").mkdir()
        (prog / "qa" / "proof.json").write_text("{\"ok\": true}\n", encoding="utf-8")
        commit_all(prog, "qa proof")
        d = next_json(prog)
        assert d["phase"] == "7" and d["fresh_session"] is True and d["next_command"] == "/sdlc-review"

        # MERGE_EVIDENCE.md with APPROVE -> Phase 8
        (prog / "MERGE_EVIDENCE.md").write_text("Verdict: APPROVE\n", encoding="utf-8")
        commit_all(prog, "merge approve")
        assert next_json(prog)["phase"] == "8"

        # Release plan -> Phase 9
        (prog / "releases").mkdir()
        (prog / "releases" / "v1.md").write_text("# Release v1\n", encoding="utf-8")
        commit_all(prog, "release")
        assert next_json(prog)["phase"] == "9"

        # Fast track skips 0,2,3,3b,4,9 and caps retry at 1
        fast = root / "fast"
        fast.mkdir()
        git_ok(fast, ["init", "-b", "main"])
        git_ok(fast, ["config", "user.email", "test@example.local"])
        git_ok(fast, ["config", "user.name", "Test"])
        assert invoke(fast, ["claim", "--agent", "local:opencode", "--track", "fast"]).returncode == 0
        assert invoke(fast, ["release", "--agent", "local:opencode", "--retry-round", "1"]).returncode == 0
        d = next_json(fast)
        assert d["track"] == "fast" and d["max_retry"] == 1 and d["retry_round"] == 1
        assert d["phase"] == "1" and "0–" in d["progress_strip"] and "9–" in d["progress_strip"]

        # Explicit baton override + external receipt in $TMPDIR
        ext_receipt = root / "external-receipt.json"
        ext_receipt.write_text("{}\n", encoding="utf-8")
        assert invoke(
            prog,
            ["claim", "--agent", "t3:codex", "--track", "full", "--phase", "6"],
        ).returncode == 0
        assert invoke(
            prog,
            ["release", "--agent", "t3:codex", "--phase", "6", "--retry-round", "1",
             "--receipt", str(ext_receipt), "--next", "/sdlc-test", "--fresh-review", "--note", "resume test"],
        ).returncode == 0
        d = next_json(prog)
        assert d["source"] == "baton" and d["next_command"] == "/sdlc-test"
        assert d["retry_round"] == 1 and d["fresh_session"] is True
        assert d["receipt_status"] == "external_unchecked" and d["resume_prompt"] == "resume test"

        # Single-shot release --track override (without prior claim --track)
        rel_fast = root / "rel-fast"
        rel_fast.mkdir()
        git_ok(rel_fast, ["init", "-b", "main"])
        git_ok(rel_fast, ["config", "user.email", "test@example.local"])
        git_ok(rel_fast, ["config", "user.name", "Test"])
        r = invoke(
            rel_fast,
            ["release", "--agent", "dsh", "--track", "fast", "--phase", "6",
             "--retry-round", "1", "--next", "/sdlc-test"],
        )
        assert r.returncode == 0, f"{r.stdout} {r.stderr}"
        d = next_json(rel_fast)
        assert d["track"] == "fast" and d["max_retry"] == 1 and d["retry_round"] == 1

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
    p_rel.add_argument("--track", choices=("fast", "full"), help="workflow track (preserves existing baton track if omitted)")
    p_rel.add_argument("--retry-round", type=int, choices=(0, 1, 2), help="bounded auto-retry round (0-2)")
    p_rel.add_argument("--receipt", help="last verification receipt path")
    p_rel.add_argument("--next", help="next command for incoming agent")
    p_rel.add_argument("--fresh-review", action="store_true", help="require fresh-context review next")
    p_rel.add_argument("--note", help="brief handoff note")
    p_rel.add_argument("--force", action="store_true", help="release even if held by another agent")

    sub.add_parser("status", parents=[common], help="read-only baton status for current branch")
    sub.add_parser("next", parents=[common], help="read-only state detector: suggest next phase/command and 1/2/3 choices")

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
    if args.command == "next":
        return cmd_next(args, cwd)
    if args.command == "clear":
        return cmd_clear(args, cwd)
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
