"""Gates 1-4 Harbor 0.25.0 Validator: static schema/LF check, nop=0.0, oracle=1.0, stability."""

from __future__ import annotations

import shutil
import subprocess
import sys
import time
import tomllib
from collections.abc import Callable
from pathlib import Path

from harbor.models.task.task import Task

from backend.core.fs_utils import assert_no_crlf, read_json
from backend.core.models import SHA40_RE, GateResult

ALLOWED_TASK_TOML_TOP_KEYS = frozenset(
    {"schema_version", "version", "artifacts", "task", "metadata", "verifier", "agent", "environment", "solution", "source"}
)

RunnerFn = Callable[[list[str], int], subprocess.CompletedProcess[str]]


def resolve_harbor_executable(explicit: str | None = None) -> str:
    """Locate the ``harbor`` CLI executable (preferring active venv Scripts/bin)."""
    if explicit:
        return explicit
    venv_dir = Path(sys.executable).resolve().parent
    for name in ("harbor.exe", "harbor"):
        candidate = venv_dir / name
        if candidate.exists():
            return str(candidate)
    found = shutil.which("harbor")
    if found:
        return found
    raise FileNotFoundError("harbor CLI not found. Install harbor==0.25.* in your Python 3.12 environment.")


def validate_static_gate(task_dir: Path | str) -> tuple[bool, bool, list[str]]:
    """Gate 1: Validate strict LF line endings, required files, Dockerfile rules, and Harbor Task schema."""
    path = Path(task_dir)
    errors: list[str] = []
    lf_ok = True
    schema_ok = False

    try:
        assert_no_crlf(path)
    except ValueError as exc:
        lf_ok = False
        errors.append(str(exc))

    required = [
        path / "instruction.md",
        path / "task.toml",
        path / "environment" / "Dockerfile",
        path / "solution" / "solve.sh",
        path / "solution" / "patch.diff",
        path / "tests" / "test.sh",
        path / "tests" / "grade.py",
        path / "tests" / "fail_to_pass.json",
        path / "tests" / "pass_to_pass.json",
    ]
    for req in required:
        if not req.exists():
            errors.append(f"Missing required task file: {req.relative_to(path)}")

    dockerfile = path / "environment" / "Dockerfile"
    if dockerfile.exists():
        content = dockerfile.read_text(encoding="utf-8", errors="replace")
        if "pip install" in content and "harbor" in content.lower():
            errors.append("Dockerfile must NOT install harbor inside the task container")

    try:
        task_toml = path / "task.toml"
        if task_toml.exists():
            raw_toml = tomllib.loads(task_toml.read_text(encoding="utf-8"))
            unknown_keys = sorted(set(raw_toml.keys()) - ALLOWED_TASK_TOML_TOP_KEYS)
            if unknown_keys:
                raise ValueError(f"Unknown top-level task.toml key(s): {', '.join(unknown_keys)}")
            meta = raw_toml.get("metadata") or {}
            base_commit = meta.get("base_commit")
            if base_commit is not None and not SHA40_RE.match(str(base_commit)):
                raise ValueError(f"metadata.base_commit must be a 40-char git SHA, got {base_commit!r}")
        Task(path)
        schema_ok = True
    except Exception as exc:  # noqa: BLE001
        errors.append(f"Harbor 0.25.0 TaskConfig schema validation failed: {exc}")

    return schema_ok, lf_ok, errors


def extract_reward_from_job_dir(job_dir: Path) -> tuple[list[float], list[str]]:
    """Extract per-trial scalar rewards and any exception details from a Harbor 0.25.0 output tree."""
    rewards: list[float] = []
    exceptions: list[str] = []

    trial_results = sorted(p for p in job_dir.rglob("result.json") if p.parent != job_dir)
    for result_file in trial_results:
        data = read_json(result_file)
        if "verifier_result" not in data:
            continue
        exc_info = data.get("exception_info")
        if exc_info:
            exceptions.append(str(exc_info))
        verifier_res = data.get("verifier_result") or {}
        reward_map = verifier_res.get("rewards") or {}
        reward_val = reward_map.get("reward")
        if reward_val is not None:
            rewards.append(float(reward_val))

    if not rewards:
        for txt in sorted(job_dir.rglob("reward.txt")):
            raw = txt.read_text(encoding="utf-8").strip()
            if raw:
                rewards.append(float(raw))
    return rewards, exceptions


def _default_runner(cmd: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=timeout,
        check=False,
    )


class HarborValidator:
    """Executes Harbor 0.25.0 Gate 1 (static), Gate 2 (nop=0.0), Gate 3 (oracle=1.0), Gate 4 (stability)."""

    def __init__(
        self,
        *,
        harbor_bin: str | None = None,
        timeout_sec: int = 600,
        runner: RunnerFn | None = None,
    ) -> None:
        self.harbor_bin = harbor_bin
        self.timeout_sec = timeout_sec
        self._runner = runner or _default_runner

    def _run_harbor_pass(
        self,
        task_dir: Path,
        *,
        agent: str,
        out_dir: Path,
        k: int = 1,
    ) -> tuple[list[float], list[str], float, int]:
        if out_dir.exists():
            shutil.rmtree(out_dir, ignore_errors=True)
        out_dir.mkdir(parents=True, exist_ok=True)
        exe = resolve_harbor_executable(self.harbor_bin)
        cmd = [
            exe,
            "run",
            "-p",
            str(task_dir),
            "-a",
            agent,
            "-e",
            "docker",
            "-k",
            str(k),
            "-o",
            str(out_dir),
            "--no-delete",
            "-y",
        ]
        started = time.monotonic()
        proc = self._runner(cmd, self.timeout_sec)
        duration = round(time.monotonic() - started, 3)
        rewards, exceptions = extract_reward_from_job_dir(out_dir)
        if proc.returncode != 0 and not exceptions:
            exceptions.append(f"harbor {agent} exited with code {proc.returncode}: {(proc.stderr or proc.stdout)[-800:]}")
        return rewards, exceptions, duration, proc.returncode

    def validate_task(
        self,
        task_dir: Path | str,
        output_dir: Path | str,
        *,
        stability_runs: int = 3,
    ) -> GateResult:
        """Run Gates 1-4 on ``task_dir`` and return a structured GateResult."""
        tdir = Path(task_dir).resolve()
        odir = Path(output_dir).resolve() / tdir.name
        schema_ok, lf_ok, errors = validate_static_gate(tdir)
        result = GateResult(
            task_slug=tdir.name,
            schema_ok=schema_ok,
            lf_ok=lf_ok,
            errors=list(errors),
        )
        if not (schema_ok and lf_ok):
            return result

        # Gate 2: Baseline nop pass (must equal 0.0)
        nop_rewards, nop_excs, nop_dur, _ = self._run_harbor_pass(tdir, agent="nop", out_dir=odir / "nop", k=1)
        result.nop_duration_sec = nop_dur
        result.errors.extend(nop_excs)
        if nop_rewards:
            result.nop_reward = nop_rewards[0]
            if result.nop_reward != 0.0:
                result.errors.append(f"Gate 2 failed: expected nop reward 0.0, got {result.nop_reward}")
        else:
            result.errors.append("Gate 2 failed: no nop reward emitted (possible container crash / null reward)")

        # Gate 3 + Gate 4: Oracle pass + stability (k trials, all must equal 1.0)
        k_runs = max(1, stability_runs)
        oracle_rewards, oracle_excs, oracle_dur, _ = self._run_harbor_pass(
            tdir, agent="oracle", out_dir=odir / "oracle", k=k_runs
        )
        result.oracle_duration_sec = oracle_dur
        result.errors.extend(oracle_excs)
        if oracle_rewards:
            result.oracle_reward = oracle_rewards[0]
            result.stability_rewards = oracle_rewards
            if any(r != 1.0 for r in oracle_rewards):
                result.errors.append(f"Gate 3/4 failed: expected all oracle rewards == 1.0, got {oracle_rewards}")
        else:
            result.errors.append("Gate 3 failed: no oracle reward emitted (possible container crash / null reward)")

        result.artifacts["nop_dir"] = str(odir / "nop")
        result.artifacts["oracle_dir"] = str(odir / "oracle")
        return result
