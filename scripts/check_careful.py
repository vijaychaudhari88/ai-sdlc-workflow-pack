#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Stdlib-only destructive shell command guard for CLI and PreToolUse JSON stdin."""
import json
import re
import shlex
import sys

BROAD = {
    "/", "/*", "~", "~/*", "$HOME", "$HOME/*", "${HOME}", "${HOME}/*", ".", "./", "..", "../*", "*",
    "/bin", "/boot", "/data", "/etc", "/home", "/lib", "/lib64", "/opt", "/proc", "/root",
    "/sbin", "/sys", "/System", "/usr", "/var",
}
SHELLS = {"sh", "bash", "dash", "zsh", "ash", "ksh"}
SQL_DROP_RE = re.compile(r"\bDROP\s+(?:TABLE|DATABASE|SCHEMA)\b", re.I)
SQL_TRUNC_RE = re.compile(r"(?<![-\w])TRUNCATE(?:\s+TABLE)?\b", re.I)
MKFS_RE = re.compile(r"(?:^|[;&|]\s*|\s)(?:\S*/)?mkfs(?:\.[a-z0-9_+-]+)?(?:\s|$)")
DD_DEV_RE = re.compile(r"\bof=/dev/(?!null\b|stdout\b|stderr\b|tty\b)\S+")
SPLIT_RE = re.compile(r"""((?:'[^']*'|"(?:\\.|[^"\\])*"|\\.|[^;&|\n'"])+)|[;&|\n]+""")


def _norm(tok):
    if tok in ("/", "/*"):
        return tok
    if tok.endswith("/*") and tok[:-2].rstrip("/") in BROAD:
        return tok[:-2].rstrip("/") or "/*"
    return tok.rstrip("/") or "/"


def _split_segments(cmd):
    return [m.group(1).strip() for m in SPLIT_RE.finditer(cmd) if m.group(1) and m.group(1).strip()]


def _strip_wrappers(tokens):
    i = 0
    while i < len(tokens):
        base = tokens[i].rsplit("/", 1)[-1]
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", tokens[i]):
            i += 1
        elif base in ("sudo", "env", "command", "nohup", "exec"):
            i += 1
            while i < len(tokens) and tokens[i].startswith("-"):
                i += 1
        else:
            break
    return tokens[i:]


def _check_rm(tokens):
    rec = force = after_dd = False
    targets = []
    for tok in tokens[1:]:
        if after_dd:
            targets.append(tok)
        elif tok == "--":
            after_dd = True
        elif tok == "--recursive":
            rec = True
        elif tok == "--force":
            force = True
        elif tok.startswith("-") and len(tok) > 1 and not tok.startswith("--"):
            rec |= ("r" in tok[1:] or "R" in tok[1:])
            force |= ("f" in tok[1:])
        else:
            targets.append(tok)
    if rec and force:
        for t in targets:
            if t in BROAD or _norm(t) in BROAD:
                return ("rm-rf-broad", f"destructive rm -rf target: {t}")
    return None


def _check_chmod(tokens):
    rec = after_dd = False
    mode, targets = None, []
    for tok in tokens[1:]:
        if after_dd:
            targets.append(tok)
        elif tok == "--":
            after_dd = True
        elif tok == "--recursive" or (tok.startswith("-") and not tok.startswith("--") and "R" in tok[1:]):
            rec = True
        elif not tok.startswith("-"):
            if mode is None:
                mode = tok
            else:
                targets.append(tok)
    if rec and mode in ("777", "0777"):
        for t in targets:
            if _norm(t) in BROAD:
                return ("chmod-777-broad", f"recursive chmod {mode} on broad target: {t}")
    return None


def _check_git(tokens):
    i = 1
    while i < len(tokens) and tokens[i].startswith("-"):
        i += 2 if tokens[i] in ("-C", "-c", "--git-dir", "--work-tree") else 1
    if i >= len(tokens):
        return None
    sub, rest = tokens[i], tokens[i + 1:]
    if sub == "clean":
        has_f = has_d = dry = False
        for tok in rest:
            if tok == "--":
                break
            if tok == "--force":
                has_f = True
            elif tok == "--dry-run":
                dry = True
            elif tok.startswith("-") and not tok.startswith("--"):
                has_f |= "f" in tok[1:]
                has_d |= "d" in tok[1:]
                dry |= "n" in tok[1:]
        if has_f and has_d and not dry:
            return ("git-clean-fd", "destructive git clean -fd removes untracked files/dirs")
    elif sub == "push":
        pos = []
        for tok in rest:
            if tok == "--":
                continue
            if tok == "--force" or (tok.startswith("-") and not tok.startswith("--") and "f" in tok[1:]):
                return ("git-push-force", f"destructive git push flag: {tok}")
            if not tok.startswith("-"):
                pos.append(tok)
        for ref in pos[1:]:
            if ref.startswith("+"):
                return ("git-push-refspec", f"forced refspec push: {ref}")
    return None


def check_command(cmd, depth=0):
    """Return deduplicated list of (rule_id, reason) findings for cmd."""
    if not cmd or depth > 5:
        return []
    hits = []
    if SQL_DROP_RE.search(cmd):
        hits.append(("sql-drop", "destructive SQL DROP statement detected"))
    if SQL_TRUNC_RE.search(cmd):
        hits.append(("sql-truncate", "destructive SQL TRUNCATE statement detected"))
    for seg in _split_segments(cmd):
        if MKFS_RE.search(seg):
            hits.append(("mkfs", "filesystem format command (mkfs) detected"))
        try:
            tokens = _strip_wrappers(shlex.split(seg))
        except ValueError:
            if re.search(r"\brm\s+-[a-zA-Z]*(?:[rR][a-zA-Z]*f|f[a-zA-Z]*[rR])", seg):
                hits.append(("rm-rf-parse", "unparseable rm -rf command"))
            continue
        if not tokens:
            continue
        exe = tokens[0].rsplit("/", 1)[-1]
        if exe in SHELLS:
            for idx, tok in enumerate(tokens[1:], 1):
                if tok in ("-c", "-lc", "-ec") and idx + 1 < len(tokens):
                    hits.extend(check_command(tokens[idx + 1], depth + 1))
                    break
        elif exe == "rm" and (h := _check_rm(tokens)):
            hits.append(h)
        elif exe == "chmod" and (h := _check_chmod(tokens)):
            hits.append(h)
        elif exe == "git" and (h := _check_git(tokens)):
            hits.append(h)
        elif exe == "dd" and DD_DEV_RE.search(seg):
            hits.append(("dd-block-device", "dd writes directly to a /dev target"))
    return list(dict.fromkeys(hits))


def _extract_stdin(raw):
    raw = raw.strip()
    if not raw:
        return ""
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return raw
    if isinstance(data, dict):
        for k in ("tool_input", "input"):
            if isinstance(data.get(k), dict):
                return str(data[k].get("command") or data[k].get("cmd") or "")
        return str(data.get("command") or data.get("cmd") or "")
    return ""


def _self_test():
    cases = [
        ("git status", False), ("git push --force-with-lease origin feat/x", False),
        ("git clean -nd", False), ("rm -rf ./build-cache", False),
        ("dd if=/dev/zero of=/dev/null bs=1M count=1", False),
        ("rm -rf /", True), ("rm -r -f ~/*", True), ("bash -c 'rm -rf $HOME'", True),
        ("git clean -fd", True), ("git push --force origin main", True),
        ("git push -f origin main", True), ("git push origin +HEAD:main", True),
        ("psql -c 'DROP TABLE users;'", True), ("sqlite3 app.db 'DROP DATABASE prod'", True),
        ("mysql -e 'TRUNCATE TABLE sessions'", True), ("mkfs.ext4 /dev/sda1", True),
        ("dd if=img.iso of=/dev/sda bs=4M", True), ("chmod -R 777 /", True),
    ]
    failed = [c for c, exp in cases if bool(check_command(c)) != exp]
    for c in failed:
        print(f"FAIL: {c}", file=sys.stderr)
    print(f"CHECK_CAREFUL_SELFTEST: passed={len(cases) - len(failed)}/{len(cases)} failed={len(failed)}")
    return 1 if failed else 0


def main(argv):
    if argv == ["--self-test"]:
        return _self_test()
    if argv and argv[0] == "--":
        argv = argv[1:]
    cmd = " ".join(argv) if argv else _extract_stdin(sys.stdin.read())
    findings = check_command(cmd)
    for rule_id, reason in findings:
        print(f"BLOCKED [{rule_id}]: {reason}", file=sys.stderr)
    return 2 if findings else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
