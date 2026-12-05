"""Backend unit tests for backend.core.harbor_validator (Gate 1-4 parsing & enforcement)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from backend.core.fs_utils import write_json_atomic, write_lf_text
from backend.core.harbor_validator import (
    HarborValidator,
    extract_reward_from_job_dir,
    validate_static_gate,
)
from backend.core.models import (
    FeatureProposal,
    RepoContext,
    SynthesisResult,
    TaskSpec,
    TestSuiteResult,
    VariationAxis,
)
from backend.core.package_builder import build_task_package


def _make_valid_package(tmp_path: Path) -> Path:
    proposal = FeatureProposal(
        task_slug="sample-task",
        title="Sample Task",
        axis=VariationAxis.AXIS_1_PARAM_TYPE,
        summary="Sample additive feature",
        target_modules=["src/click/types.py"],
        public_symbols=["SampleType"],
        rationale="Test",
    )
    return build_task_package(
        spec=TaskSpec(task_slug="sample-task", proposal=proposal, instruction_md="# Feature: Sample\n"),
        synthesis=SynthesisResult(task_slug="sample-task", patch_diff="diff --git a/a.py b/a.py\n"),
        test_suite=TestSuiteResult(
            task_slug="sample-task",
            test_filename="test_sample_task.py",
            test_code="def test_x():\n    assert True\n",
            fail_to_pass_nodes=["tests/test_sample_task.py::test_x"],
        ),
        repo_ctx=RepoContext(
            repo_name="pallets/click",
            repo_url="https://github.com/pallets/click.git",
            base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
            release_tag="8.5.1",
            license_id="BSD-3-Clause",
            local_path="/tmp/click",
            pass_to_pass_tests=["tests/test_basic.py"],
        ),
        templates_dir=Path("TEMPLATES"),
        output_root=tmp_path / "tasks",
    )


def test_validate_static_gate_passes_clean_package_and_fails_crlf(tmp_path: Path) -> None:
    task_dir = _make_valid_package(tmp_path)
    schema_ok, lf_ok, errors = validate_static_gate(task_dir)
    assert schema_ok is True
    assert lf_ok is True
    assert errors == []

    # Inject CRLF into solve.sh
    (task_dir / "solution" / "solve.sh").write_bytes(b"#!/usr/bin/env bash\r\nexit 0\r\n")
    _, lf_ok2, errors2 = validate_static_gate(task_dir)
    assert lf_ok2 is False
    assert any("CRLF" in e for e in errors2)


def test_extract_reward_from_job_dir_reads_trial_result_and_reward_txt(tmp_path: Path) -> None:
    trial = tmp_path / "2026-12-05__10-00-00" / "sample-task__abc"
    (trial / "verifier").mkdir(parents=True)
    write_json_atomic(
        trial / "result.json",
        {"verifier_result": {"rewards": {"reward": 1.0}}, "exception_info": None},
    )
    write_lf_text(trial / "verifier" / "reward.txt", "1.0\n")

    rewards, exceptions = extract_reward_from_job_dir(tmp_path)
    assert rewards == [1.0]
    assert exceptions == []


def test_harbor_validator_orchestrates_nop_oracle_and_stability(tmp_path: Path) -> None:
    task_dir = _make_valid_package(tmp_path)

    def fake_runner(cmd: list[str], timeout: int) -> subprocess.CompletedProcess[str]:
        agent = cmd[cmd.index("-a") + 1]
        out_dir = Path(cmd[cmd.index("-o") + 1])
        k = int(cmd[cmd.index("-k") + 1])
        reward = 0.0 if agent == "nop" else 1.0
        for idx in range(k):
            trial = out_dir / "run_01" / f"sample-task__t{idx}"
            (trial / "verifier").mkdir(parents=True, exist_ok=True)
            write_json_atomic(
                trial / "result.json",
                {"verifier_result": {"rewards": {"reward": reward}}, "exception_info": None},
            )
            write_lf_text(trial / "verifier" / "reward.txt", f"{reward}\n")
        return subprocess.CompletedProcess(cmd, 0, stdout="ok", stderr="")

    validator = HarborValidator(harbor_bin="harbor", runner=fake_runner)
    result = validator.validate_task(task_dir, output_dir=tmp_path / "out", stability_runs=3)
    assert result.schema_ok is True
    assert result.lf_ok is True
    assert result.nop_reward == 0.0
    assert result.oracle_reward == 1.0
    assert result.stability_rewards == [1.0, 1.0, 1.0]
    assert result.errors == []
