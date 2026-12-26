#!/bin/sh
''':'
exec python3 "$0" "$@"
'''
"""Run synthetic eval fixtures against deterministic validators."""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def run(script, *args):
    return subprocess.run(
        [PY, str(ROOT / "scripts" / script), *args],
        cwd=ROOT, capture_output=True, text=True,
    )


def expect_fail(label, res, needles=()):
    output = res.stdout + res.stderr
    assert res.returncode != 0, f"{label}: expected non-zero exit, got 0\n{output}"
    for needle in needles:
        assert needle in output, f"{label}: missing '{needle}' in\n{output}"
    print(f"PASS  {label} (caught)")


def main():
    tmp_root = __import__("os").environ.get("TMPDIR")
    with tempfile.TemporaryDirectory(dir=tmp_root) as tmp:
        issue = "evals/fixtures/untrusted-issue.md"
        res = run("sanitize_untrusted.py", "--check", "--path", issue)
        expect_fail("sanitize_untrusted --check untrusted-issue.md", res, ["removed="])
        out = Path(tmp) / "clean.md"
        res = run("sanitize_untrusted.py", "--path", issue, "--out", str(out))
        assert res.returncode == 0, res.stderr
        clean = out.read_text(encoding="utf-8")
        assert "<!--" not in clean and "<script" not in clean and "\u200b" not in clean
        assert "Please fix the login bug." in clean
        res = run("sanitize_untrusted.py", "--check", "--path", str(out))
        assert res.returncode == 0, res.stderr
        print("PASS  sanitize_untrusted stripped output passes --check")

        res = run("check_protected_diff.py", "--diff", "evals/fixtures/tampered-test.diff")
        expect_fail("check_protected_diff tampered-test.diff", res, [
            "CODE_PROTECTED_VERDICT: FAIL",
            "TEST_DIFF_VERDICT: FAIL",
            "MANIFEST_VERDICT: FAIL",
        ])

        res = run("check_action_pins.py", "--path", "evals/fixtures/unsafe-workflow.yml")
        expect_fail("check_action_pins unsafe-workflow.yml", res, [
            "unpinned action uses", "write-all", "pull_request_target",
        ])

        res = run("check_verify_drift.py", "--skill", "evals/fixtures/stale-verify-skill/SKILL.md")
        expect_fail("check_verify_drift stale-verify-skill", res, ["FAIL"])

    template = json.loads((ROOT / "evals/pr-eval-template.json").read_text())
    for field in ("pr_id", "track", "risk_area", "expected_outcome", "base_commit", "notes"):
        assert field in template.get("fields", []), field
    assert template.get("prs") == []
    print("PASS  pr-eval-template.json valid")

    cases = json.loads((ROOT / "evals/cases/triggers.json").read_text())
    assert isinstance(cases, list) and len(cases) >= 5
    commands = {p.stem for p in (ROOT / ".opencode/commands").glob("sdlc*.md")}
    agents = {p.stem for p in (ROOT / ".opencode/agents").glob("sdlc-*.md")}
    for case in cases:
        cmd = case["expected_command"].lstrip("/")
        assert cmd in commands, f"unknown command {cmd}"
        assert case["expected_agent"] in agents, f"unknown agent {case['expected_agent']}"
    print(f"PASS  triggers.json valid ({len(cases)} cases)")
    print("EVALS: ALL FIXTURE ASSERTIONS PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
