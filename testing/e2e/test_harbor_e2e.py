"""End-to-end tests validating Harbor 0.25.0 task packages offline and (with -m docker) in Docker."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.core.config import CLICK_BASE_COMMIT, CLICK_REPO_URL
from backend.core.harbor_validator import HarborValidator, validate_static_gate
from backend.core.models import (
    FeatureProposal,
    RepoContext,
    SynthesisResult,
    TaskSpec,
    TestSuiteResult,
    VariationAxis,
)
from backend.core.package_builder import build_task_package


def test_e2e_generated_packages_or_synthetic_package_pass_harbor_static_gate(tmp_path: Path) -> None:
    tasks_root = Path("tasks")
    existing = [p for p in tasks_root.iterdir() if p.is_dir() and (p / "task.toml").exists()] if tasks_root.exists() else []
    if existing:
        for task_dir in sorted(existing):
            schema_ok, lf_ok, errors = validate_static_gate(task_dir)
            assert schema_ok is True, f"{task_dir.name}: {errors}"
            assert lf_ok is True, f"{task_dir.name}: {errors}"
            assert errors == [], f"{task_dir.name}: {errors}"
    else:
        proposal = FeatureProposal(
            task_slug="e2e-smoke-task",
            title="E2E Smoke Task",
            axis=VariationAxis.AXIS_1_PARAM_TYPE,
            summary="Verify E2E package builder Harbor 0.25.0 contract",
            target_modules=["src/click/types.py"],
            public_symbols=["E2ESmokeType"],
            rationale="E2E offline check",
        )
        pkg = build_task_package(
            spec=TaskSpec(task_slug="e2e-smoke-task", proposal=proposal, instruction_md="# Feature: E2E\n"),
            synthesis=SynthesisResult(task_slug="e2e-smoke-task", patch_diff="diff --git a/a.py b/a.py\n"),
            test_suite=TestSuiteResult(
                task_slug="e2e-smoke-task",
                test_filename="test_e2e_smoke_task.py",
                test_code="def test_smoke():\n    assert True\n",
                fail_to_pass_nodes=["tests/test_e2e_smoke_task.py::test_smoke"],
            ),
            repo_ctx=RepoContext(
                repo_name="pallets/click",
                repo_url=CLICK_REPO_URL,
                base_commit=CLICK_BASE_COMMIT,
                release_tag="8.5.1",
                license_id="BSD-3-Clause",
                local_path=".",
                pass_to_pass_tests=["tests/test_basic.py"],
            ),
            templates_dir=Path("TEMPLATES"),
            output_root=tmp_path / "tasks",
        )
        schema_ok, lf_ok, errors = validate_static_gate(pkg)
        assert schema_ok is True and lf_ok is True and errors == []


@pytest.mark.docker
def test_e2e_docker_harbor_validates_committed_tasks(tmp_path: Path) -> None:
    tasks_root = Path("tasks")
    task_dirs = sorted(p for p in tasks_root.iterdir() if p.is_dir() and (p / "task.toml").exists()) if tasks_root.exists() else []
    if not task_dirs:
        pytest.skip("No committed task packages under tasks/ yet")
    validator = HarborValidator()
    gate = validator.validate_task(task_dirs[0], output_dir=tmp_path / "harbor_e2e", stability_runs=1)
    assert gate.nop_reward == 0.0
    assert gate.oracle_reward == 1.0
    assert gate.errors == []
