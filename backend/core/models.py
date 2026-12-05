"""Pydantic domain models for the TaskForge-AI Coding Task Factory pipeline."""

from __future__ import annotations

import re
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field, field_validator

SHA40_RE = re.compile(r"^[0-9a-f]{40}$")
SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")


class VariationAxis(str, Enum):
    """Five orthogonal additive library variation axes for pallets/click."""

    AXIS_1_PARAM_TYPE = "axis_1_param_type"
    AXIS_2_OPTION_CONSTRAINTS = "axis_2_option_constraints"
    AXIS_3_DISPATCH_LIFECYCLE = "axis_3_dispatch_lifecycle"
    AXIS_4_INTROSPECTION_FORMATTING = "axis_4_introspection_formatting"
    AXIS_5_CONTEXT_ERROR_RECOVERY = "axis_5_context_error_recovery"


class SymbolSummary(BaseModel):
    """AST-indexed public module/class/function metadata."""

    module: str
    file_path: str
    classes: list[str] = Field(default_factory=list)
    functions: list[str] = Field(default_factory=list)
    exports: list[str] = Field(default_factory=list)
    methods_by_class: dict[str, list[str]] = Field(default_factory=dict)


class RepoContext(BaseModel):
    """Immutable baseline snapshot of the ingested target repository."""

    repo_name: str
    repo_url: str
    base_commit: str
    release_tag: str
    license_id: str
    local_path: str
    pass_to_pass_tests: list[str] = Field(default_factory=list)
    symbols: list[SymbolSummary] = Field(default_factory=list)
    existing_symbol_names: list[str] = Field(default_factory=list)
    recent_commit_subjects: list[str] = Field(default_factory=list)
    baseline_passed_count: int = 0
    baseline_duration_sec: float = 0.0

    @field_validator("base_commit")
    @classmethod
    def _validate_sha(cls, value: str) -> str:
        if not SHA40_RE.match(value):
            raise ValueError("base_commit must be a 40-character lowercase hex git SHA")
        return value


class FeatureProposal(BaseModel):
    """Candidate additive feature proposal aligned to one variation axis."""

    task_slug: str
    title: str
    axis: VariationAxis
    summary: str
    target_modules: list[str] = Field(min_length=1)
    public_symbols: list[str] = Field(min_length=1)
    rationale: str
    difficulty: str = "medium"
    keywords: list[str] = Field(default_factory=lambda: ["python", "cli", "click"])
    is_backup: bool = False

    @field_validator("task_slug")
    @classmethod
    def _validate_slug(cls, value: str) -> str:
        if not SLUG_RE.match(value):
            raise ValueError(f"task_slug must be kebab-case lowercase ASCII: {value!r}")
        return value


class TaskSpec(BaseModel):
    """Spec-first natural-language contract for a single task package."""

    task_slug: str
    proposal: FeatureProposal
    instruction_md: str
    acceptance_criteria: list[str] = Field(default_factory=list)
    examples: list[str] = Field(default_factory=list)


class FileEdit(BaseModel):
    """Structured source edit emitted by solution synthesizer."""

    file_path: str
    content: str


class SynthesisResult(BaseModel):
    """Verified reference patch synthesized inside an isolated git worktree."""

    task_slug: str
    patch_diff: str
    modified_files: list[str] = Field(default_factory=list)
    repair_attempts: int = 0
    local_pytest_passed: bool = True
    notes: list[str] = Field(default_factory=list)


class TestSuiteResult(BaseModel):
    """Generated adversarial fail_to_pass pytest suite verified RED then GREEN."""

    __test__ = False

    task_slug: str
    test_filename: str
    test_code: str
    fail_to_pass_nodes: list[str] = Field(min_length=1)
    baseline_red_verified: bool = False
    patched_green_verified: bool = False


class MutantOutcome(BaseModel):
    """Outcome of executing fail_to_pass against a single diff-scoped AST mutant."""

    mutant_id: str
    operator: str
    file_path: str
    line: int
    description: str = ""
    killed: bool
    duration_sec: float = 0.0


class MutationReport(BaseModel):
    """Aggregate AST mutation testing report for one task."""

    task_slug: str
    mutants: list[MutantOutcome] = Field(default_factory=list)

    @property
    def total_mutants(self) -> int:
        return len(self.mutants)

    @property
    def killed_mutants(self) -> int:
        return sum(1 for m in self.mutants if m.killed)

    @property
    def kill_rate(self) -> float:
        if not self.mutants:
            return 0.0
        return self.killed_mutants / len(self.mutants)

    def passed(self, threshold: float = 0.80) -> bool:
        return self.total_mutants > 0 and self.kill_rate >= threshold


class GateResult(BaseModel):
    """5-gate verification summary for a single generated Harbor task package."""

    task_slug: str
    schema_ok: bool = False
    lf_ok: bool = True
    patch_apply_ok: bool = True
    nop_reward: float | None = None
    oracle_reward: float | None = None
    nop_duration_sec: float = 0.0
    oracle_duration_sec: float = 0.0
    stability_rewards: list[float] = Field(default_factory=list)
    mutation_kill_rate: float = 0.0
    mutation_report: MutationReport | None = None
    errors: list[str] = Field(default_factory=list)
    artifacts: dict[str, Any] = Field(default_factory=dict)

    @property
    def all_passed(self) -> bool:
        stability_ok = (not self.stability_rewards) or all(r == 1.0 for r in self.stability_rewards)
        return (
            self.schema_ok
            and self.lf_ok
            and self.patch_apply_ok
            and self.nop_reward == 0.0
            and self.oracle_reward == 1.0
            and stability_ok
            and self.mutation_kill_rate >= 0.80
            and not self.errors
        )


class FailureRecord(BaseModel):
    """Real failure and automated/manual fix record for evidence/FAILURES_AND_FIXES.md."""

    stage: str
    task_slug: str = "pipeline"
    symptom: str
    root_cause: str
    fix_applied: str
    outcome: str = "resolved"


class PipelineRunReport(BaseModel):
    """End-to-end execution report compiled into evidence/VALIDATION_REPORT.md."""

    repo_name: str
    base_commit: str
    release_tag: str = "8.5.1"
    tasks: list[GateResult] = Field(default_factory=list)
    synthesis_attempts: dict[str, int] = Field(default_factory=dict)
    failures: list[FailureRecord] = Field(default_factory=list)

    @property
    def all_tasks_passed(self) -> bool:
        return bool(self.tasks) and all(t.all_passed for t in self.tasks)
