"""Unit tests for backend.core.models Pydantic schemas."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from backend.core.models import (
    FeatureProposal,
    GateResult,
    MutationReport,
    MutantOutcome,
    PipelineRunReport,
    RepoContext,
    SynthesisResult,
    TaskSpec,
    VariationAxis,
)


def test_repo_context_validates_40_char_sha() -> None:
    ctx = RepoContext(
        repo_name="pallets/click",
        repo_url="https://github.com/pallets/click.git",
        base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        release_tag="8.5.1",
        license_id="BSD-3-Clause",
        local_path="/tmp/click",
        pass_to_pass_tests=["tests/test_basic.py"],
    )
    assert len(ctx.base_commit) == 40
    assert ctx.license_id == "BSD-3-Clause"

    with pytest.raises(ValidationError):
        RepoContext(
            repo_name="pallets/click",
            repo_url="https://github.com/pallets/click.git",
            base_commit="shortsha",
            release_tag="8.5.1",
            license_id="BSD-3-Clause",
            local_path="/tmp/click",
        )


def test_feature_proposal_slug_and_axis_validation() -> None:
    prop = FeatureProposal(
        task_slug="byte-size-param-type",
        title="ByteSizeParamType for Human-Readable Sizes",
        axis=VariationAxis.AXIS_1_PARAM_TYPE,
        summary="Add additive ByteSizeParamType parsing KB/MB/GiB units.",
        target_modules=["src/click/types.py", "src/click/__init__.py"],
        public_symbols=["ByteSizeParamType"],
        rationale="Enables declarative size options without boilerplate.",
        difficulty="medium",
    )
    assert prop.axis == VariationAxis.AXIS_1_PARAM_TYPE

    with pytest.raises(ValidationError):
        FeatureProposal(
            task_slug="Invalid Slug!",
            title="Bad",
            axis=VariationAxis.AXIS_1_PARAM_TYPE,
            summary="Bad slug",
            target_modules=["src/click/types.py"],
            public_symbols=["Bad"],
            rationale="Invalid",
        )


def test_mutation_report_computes_kill_rate() -> None:
    report = MutationReport(
        task_slug="byte-size-param-type",
        mutants=[
            MutantOutcome(mutant_id="m1", operator="invert_bool", file_path="src/click/types.py", line=10, killed=True),
            MutantOutcome(mutant_id="m2", operator="boundary_shift", file_path="src/click/types.py", line=20, killed=True),
            MutantOutcome(mutant_id="m3", operator="remove_raise", file_path="src/click/types.py", line=30, killed=True),
            MutantOutcome(mutant_id="m4", operator="return_none", file_path="src/click/types.py", line=40, killed=False),
        ],
    )
    assert report.total_mutants == 4
    assert report.killed_mutants == 3
    assert report.kill_rate == pytest.approx(0.75)
    assert report.passed(threshold=0.80) is False
    assert report.passed(threshold=0.75) is True


def test_pipeline_run_report_and_supporting_models() -> None:
    spec = TaskSpec(
        task_slug="byte-size-param-type",
        proposal=FeatureProposal(
            task_slug="byte-size-param-type",
            title="ByteSizeParamType",
            axis=VariationAxis.AXIS_1_PARAM_TYPE,
            summary="Add ByteSizeParamType",
            target_modules=["src/click/types.py"],
            public_symbols=["ByteSizeParamType"],
            rationale="Additive type",
        ),
        instruction_md="# Feature: ByteSizeParamType\n",
        acceptance_criteria=["Parses 10KB to 10000"],
    )
    synth = SynthesisResult(
        task_slug=spec.task_slug,
        patch_diff="diff --git a/src/click/types.py b/src/click/types.py\n",
        modified_files=["src/click/types.py"],
        repair_attempts=1,
    )
    gate = GateResult(
        task_slug=spec.task_slug,
        schema_ok=True,
        nop_reward=0.0,
        oracle_reward=1.0,
        stability_rewards=[1.0, 1.0, 1.0],
        mutation_kill_rate=1.0,
    )
    assert gate.all_passed is True
    run_report = PipelineRunReport(
        repo_name="pallets/click",
        base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        tasks=[gate],
        synthesis_attempts={spec.task_slug: synth.repair_attempts},
    )
    assert run_report.all_tasks_passed is True
