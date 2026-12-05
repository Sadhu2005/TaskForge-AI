"""Backend unit tests for backend.core.package_builder (Harbor 0.25.0 assembly + TaskConfig check)."""

from __future__ import annotations

from pathlib import Path

from harbor.models.task.task import Task

from backend.core.fs_utils import assert_no_crlf, read_json
from backend.core.models import (
    FeatureProposal,
    RepoContext,
    SynthesisResult,
    TaskSpec,
    TestSuiteResult,
    VariationAxis,
)
from backend.core.package_builder import build_task_package


def test_package_builder_emits_valid_harbor_025_task_with_lf_endings(tmp_path: Path) -> None:
    proposal = FeatureProposal(
        task_slug="duration-param-type",
        title="DurationParamType",
        axis=VariationAxis.AXIS_1_PARAM_TYPE,
        summary="Add DurationParamType parsing human durations",
        target_modules=["src/click/types.py", "src/click/__init__.py"],
        public_symbols=["DurationParamType"],
        rationale="Typed duration parsing",
    )
    spec = TaskSpec(
        task_slug=proposal.task_slug,
        proposal=proposal,
        instruction_md="# Feature: DurationParamType\n\n## Context\npallets/click\n",
    )
    synth = SynthesisResult(
        task_slug=proposal.task_slug,
        patch_diff="diff --git a/src/click/types.py b/src/click/types.py\n",
        modified_files=["src/click/types.py"],
    )
    suite = TestSuiteResult(
        task_slug=proposal.task_slug,
        test_filename="test_duration_param_type.py",
        test_code="def test_parse():\n    assert True\n",
        fail_to_pass_nodes=["tests/test_duration_param_type.py::test_parse"],
        baseline_red_verified=True,
        patched_green_verified=True,
    )
    ctx = RepoContext(
        repo_name="pallets/click",
        repo_url="https://github.com/pallets/click.git",
        base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        release_tag="8.5.1",
        license_id="BSD-3-Clause",
        local_path="/tmp/click",
        pass_to_pass_tests=["tests/test_basic.py", "tests/test_options.py"],
    )

    out_dir = build_task_package(
        spec=spec,
        synthesis=synth,
        test_suite=suite,
        repo_ctx=ctx,
        templates_dir=Path("TEMPLATES"),
        output_root=tmp_path / "tasks",
    )

    # Verify LF line endings across all files
    assert_no_crlf(out_dir)

    # Verify Harbor 0.25.0 official Task model loads cleanly
    harbor_task = Task(out_dir)
    assert harbor_task.name == "taskforge/duration-param-type"
    assert harbor_task.config.schema_version == "1.4"
    assert harbor_task.config.metadata["base_commit"] == ctx.base_commit
    assert harbor_task.config.verifier.environment_mode.value == "shared"

    # Verify Dockerfile never installs harbor
    dockerfile = (out_dir / "environment" / "Dockerfile").read_text(encoding="utf-8")
    assert "pip install" in dockerfile and "harbor" not in dockerfile.lower()
    assert ctx.base_commit in dockerfile

    # Verify test artifacts
    assert read_json(out_dir / "tests" / "fail_to_pass.json") == suite.fail_to_pass_nodes
    assert read_json(out_dir / "tests" / "pass_to_pass.json") == ctx.pass_to_pass_tests
