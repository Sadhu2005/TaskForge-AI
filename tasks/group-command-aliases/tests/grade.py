#!/usr/bin/env python3
"""Harbor 0.25.0 Track 1 Verifier Grader.

Executes pass_to_pass regression tests and fail_to_pass feature tests inside /repo,
computes the strict Innodata Track 1 scalar reward, writes it to
/logs/verifier/reward.txt, and emits structured diagnostics to
/logs/verifier/grade_report.json.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
from pathlib import Path

REPO_DIR = Path("/repo")
TESTS_MOUNT = Path("/tests")
LOG_DIR = Path("/logs/verifier")
REWARD_PATH = LOG_DIR / "reward.txt"
REPORT_PATH = LOG_DIR / "grade_report.json"


def _run_pytest(args: list[str], junit_path: Path) -> tuple[int, str, float]:
    cmd = [sys.executable, "-m", "pytest", *args, f"--junitxml={junit_path}", "-q"]
    t0 = time.monotonic()
    proc = subprocess.run(
        cmd,
        cwd=str(REPO_DIR),
        capture_output=True,
        text=True,
        check=False,
    )
    elapsed = round(time.monotonic() - t0, 3)
    output = (proc.stdout or "") + "\n" + (proc.stderr or "")
    return proc.returncode, output.strip(), elapsed


def _parse_junit(junit_path: Path) -> dict[str, int]:
    if not junit_path.exists():
        return {"tests": 0, "failures": 0, "errors": 0, "skipped": 0, "passed": 0}
    root = ET.parse(junit_path).getroot()
    suites = [root] if root.tag == "testsuite" else list(root.findall("testsuite"))
    tests = sum(int(s.attrib.get("tests", 0)) for s in suites)
    failures = sum(int(s.attrib.get("failures", 0)) for s in suites)
    errors = sum(int(s.attrib.get("errors", 0)) for s in suites)
    skipped = sum(int(s.attrib.get("skipped", 0)) for s in suites)
    passed = max(0, tests - failures - errors - skipped)
    return {
        "tests": tests,
        "failures": failures,
        "errors": errors,
        "skipped": skipped,
        "passed": passed,
    }


def _stage_feature_tests() -> list[Path]:
    staged: list[Path] = []
    dest_dir = REPO_DIR / "tests"
    dest_dir.mkdir(parents=True, exist_ok=True)
    for src in sorted(TESTS_MOUNT.glob("test_*.py")):
        dest = dest_dir / src.name
        shutil.copy2(src, dest)
        staged.append(dest)
    return staged


def compute_reward(
    *,
    p2p_ok: bool,
    f2p_stats: dict[str, int],
    f2p_exit: int,
    f2p_requested: int,
) -> float:
    """Compute strict Track 1 scalar reward (any pass_to_pass failure forces 0.0)."""
    if not p2p_ok or f2p_requested == 0:
        return 0.0
    if f2p_exit == 0 and f2p_stats.get("passed", 0) >= f2p_requested:
        return 1.0
    return round(min(f2p_stats.get("passed", 0), f2p_requested) / f2p_requested, 6)


def main() -> int:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    fail_to_pass: list[str] = json.loads((TESTS_MOUNT / "fail_to_pass.json").read_text(encoding="utf-8"))
    pass_to_pass: list[str] = json.loads((TESTS_MOUNT / "pass_to_pass.json").read_text(encoding="utf-8"))

    # 1. Run existing regression tests (pass_to_pass) BEFORE staging hidden feature tests
    p2p_junit = LOG_DIR / "pass_to_pass_junit.xml"
    p2p_args = pass_to_pass if pass_to_pass else ["tests"]
    p2p_rc, p2p_out, p2p_sec = _run_pytest(p2p_args, p2p_junit)
    p2p_stats = _parse_junit(p2p_junit)
    regression_ok = (p2p_rc == 0) and (p2p_stats["failures"] == 0) and (p2p_stats["errors"] == 0)

    # 2. Stage hidden feature tests and execute fail_to_pass
    staged = _stage_feature_tests()
    try:
        f2p_junit = LOG_DIR / "fail_to_pass_junit.xml"
        f2p_rc, f2p_out, f2p_sec = _run_pytest(fail_to_pass, f2p_junit)
        f2p_stats = _parse_junit(f2p_junit)
    finally:
        for path in staged:
            path.unlink(missing_ok=True)

    # 3. Compute strict Track 1 reward
    total_f2p = len(fail_to_pass)
    reward = compute_reward(
        p2p_ok=regression_ok,
        f2p_stats=f2p_stats,
        f2p_exit=f2p_rc,
        f2p_requested=total_f2p,
    )

    REWARD_PATH.write_text(f"{reward}\n", encoding="utf-8")
    report = {
        "reward": reward,
        "regression_ok": regression_ok,
        "pass_to_pass": {
            "requested": len(pass_to_pass),
            "exit_code": p2p_rc,
            "duration_sec": p2p_sec,
            "stats": p2p_stats,
            "output_tail": p2p_out[-2000:],
        },
        "fail_to_pass": {
            "requested": total_f2p,
            "exit_code": f2p_rc,
            "duration_sec": f2p_sec,
            "stats": f2p_stats,
            "output_tail": f2p_out[-2000:],
        },
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"TaskForge verifier completed: reward={reward} regression_ok={regression_ok} f2p={f2p_stats}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
