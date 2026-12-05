"""Stateful End-to-End TaskForge-AI Pipeline Orchestrator with checkpointing & mutant hardening."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.core.adapters import get_adapter
from backend.core.config import PipelineConfig
from backend.core.evidence_compiler import compile_evidence_bundle
from backend.core.feature_ideator import ideate_features
from backend.core.fs_utils import read_json, write_json_atomic
from backend.core.harbor_validator import HarborValidator
from backend.core.models import (
    FailureRecord,
    FeatureProposal,
    GateResult,
    MutationReport,
    PipelineRunReport,
    RepoContext,
    SynthesisResult,
    TaskSpec,
    TestSuiteResult,
)
from backend.core.mutation_tester import run_mutation_testing
from backend.core.package_builder import build_task_package
from backend.core.repo_ingest import ingest_repository
from backend.core.solution_synthesizer import synthesize_solution
from backend.core.spec_generator import generate_task_spec
from backend.core.test_generator import generate_feature_tests
from backend.core.worktree_manager import WorktreeManager
from backend.services.llm_cache import LLMCache
from backend.services.llm_client import LLMClient


class PipelineOrchestrator:
    """Runs Stages 1-8 with resumable JSON checkpoints and automated mutant-hardening retry."""

    def __init__(
        self,
        config: PipelineConfig,
        *,
        llm_client: LLMClient | None = None,
        validator: Any | None = None,
    ) -> None:
        self.config = config
        self.config.outputs_dir.mkdir(parents=True, exist_ok=True)
        self.adapter = get_adapter(
            config.repo_name,
            repo_url=config.repo_url,
            base_commit=config.base_commit,
            release_tag=config.release_tag,
            license_id=config.license_id,
        )
        self.llm_client = llm_client or LLMClient(
            config=config.llm,
            cache=LLMCache(config.cache_dir),
            telemetry_path=config.telemetry_path,
            replay_mode=config.replay_mode,
        )
        self.validator = validator or HarborValidator(
            harbor_bin=config.harbor_executable,
            timeout_sec=config.harbor_timeout_sec,
        )
        self.failures: list[FailureRecord] = []

    def _ckpt_path(self, name: str) -> Path:
        return self.config.outputs_dir / name

    def run_ingest(self, *, run_tests: bool = True) -> RepoContext:
        ctx = ingest_repository(self.adapter, self.config.repo_cache_dir, run_tests=run_tests)
        write_json_atomic(self._ckpt_path("repo_context.json"), ctx.model_dump(mode="json"))
        return ctx

    def load_repo_context(self) -> RepoContext:
        path = self._ckpt_path("repo_context.json")
        if path.exists():
            return RepoContext.model_validate(read_json(path))
        return self.run_ingest()

    def run_ideate(self, repo_ctx: RepoContext | None = None, *, strict: bool = True) -> list[FeatureProposal]:
        ctx = repo_ctx or self.load_repo_context()
        primary, backups, report = ideate_features(ctx, self.llm_client, strict=strict)
        write_json_atomic(
            self._ckpt_path("proposals.json"),
            {
                "primary": [p.model_dump(mode="json") for p in primary],
                "backups": [p.model_dump(mode="json") for p in backups],
                "diversity_report": report.model_dump(mode="json"),
            },
        )
        return primary

    def load_proposals(self) -> list[FeatureProposal]:
        path = self._ckpt_path("proposals.json")
        if not path.exists():
            return self.run_ideate()
        data = read_json(path)
        return [FeatureProposal.model_validate(p) for p in data["primary"]]

    def generate_task(
        self,
        proposal: FeatureProposal,
        repo_ctx: RepoContext,
    ) -> tuple[Path, TaskSpec, SynthesisResult, TestSuiteResult]:
        """Run Stages 3-6 for one proposal: spec -> worktree synthesis -> RED/GREEN tests -> Harbor folder."""
        mgr = WorktreeManager(repo_ctx.local_path, self.config.worktrees_dir)
        spec = generate_task_spec(
            proposal,
            repo_ctx,
            self.llm_client,
            template_path=self.config.templates_dir / "instruction.md.template",
        )
        synthesis = synthesize_solution(
            spec=spec,
            repo_ctx=repo_ctx,
            adapter=self.adapter,
            worktree_mgr=mgr,
            llm_client=self.llm_client,
            max_repair_attempts=self.config.max_repair_attempts,
        )
        suite = generate_feature_tests(
            spec=spec,
            synthesis=synthesis,
            repo_ctx=repo_ctx,
            adapter=self.adapter,
            worktree_mgr=mgr,
            llm_client=self.llm_client,
        )
        task_dir = build_task_package(
            spec=spec,
            synthesis=synthesis,
            test_suite=suite,
            repo_ctx=repo_ctx,
            templates_dir=self.config.templates_dir,
            output_root=self.config.tasks_dir,
        )
        return task_dir, spec, synthesis, suite

    def validate_and_mutate_task(
        self,
        task_dir: Path,
        repo_ctx: RepoContext,
        *,
        spec: TaskSpec | None = None,
        synthesis: SynthesisResult | None = None,
        allow_harden: bool = True,
    ) -> GateResult:
        """Run Gates 1-5 on ``task_dir``; if a mutant survives below threshold, trigger 1 hardening cycle."""
        gate = self.validator.validate_task(
            task_dir,
            output_dir=self.config.outputs_dir / "harbor",
            stability_runs=self.config.stability_runs,
        )
        patch_diff = (task_dir / "solution" / "patch.diff").read_text(encoding="utf-8")
        fail_nodes = read_json(task_dir / "tests" / "fail_to_pass.json")
        test_files = [p for p in (task_dir / "tests").glob("test_*.py")]
        if not test_files:
            gate.errors.append("No tests/test_*.py file found for mutation testing")
            return gate

        test_file = test_files[0]
        mgr = WorktreeManager(repo_ctx.local_path, self.config.worktrees_dir)
        mut_report = run_mutation_testing(
            task_slug=task_dir.name,
            base_commit=repo_ctx.base_commit,
            patch_diff=patch_diff,
            test_filename=test_file.name,
            test_code=test_file.read_text(encoding="utf-8"),
            fail_to_pass_nodes=fail_nodes,
            adapter=self.adapter,
            worktree_mgr=mgr,
        )

        # Automated mutant-driven test-hardening feedback hook
        if (
            allow_harden
            and spec is not None
            and synthesis is not None
            and not mut_report.passed(self.config.mutation_kill_threshold)
        ):
            survivors = [m.description for m in mut_report.mutants if not m.killed]
            self.failures.append(
                FailureRecord(
                    stage="mutation-hardening",
                    task_slug=task_dir.name,
                    symptom=f"Mutation kill rate {mut_report.kill_rate:.2f} below {self.config.mutation_kill_threshold:.2f}",
                    root_cause=f"Surviving mutants: {'; '.join(survivors)}",
                    fix_applied="Triggered automated test-hardening regeneration + Gates 2-5 re-run",
                )
            )
            hardened_suite = generate_feature_tests(
                spec=spec,
                synthesis=synthesis,
                repo_ctx=repo_ctx,
                adapter=self.adapter,
                worktree_mgr=mgr,
                llm_client=self.llm_client,
                hardening_feedback=f"Strengthen assertions to kill surviving mutants: {'; '.join(survivors)}",
            )
            build_task_package(
                spec=spec,
                synthesis=synthesis,
                test_suite=hardened_suite,
                repo_ctx=repo_ctx,
                templates_dir=self.config.templates_dir,
                output_root=self.config.tasks_dir,
            )
            return self.validate_and_mutate_task(
                task_dir, repo_ctx, spec=spec, synthesis=synthesis, allow_harden=False
            )

        gate.mutation_report = mut_report
        gate.mutation_kill_rate = mut_report.kill_rate
        if not mut_report.passed(self.config.mutation_kill_threshold):
            gate.errors.append(
                f"Gate 5 failed: mutation kill rate {mut_report.kill_rate:.2f} < {self.config.mutation_kill_threshold:.2f}"
            )
        return gate

    def run_mutation_only(self, task_dir: Path, repo_ctx: RepoContext | None = None) -> MutationReport:
        ctx = repo_ctx or self.load_repo_context()
        patch_diff = (task_dir / "solution" / "patch.diff").read_text(encoding="utf-8")
        fail_nodes = read_json(task_dir / "tests" / "fail_to_pass.json")
        test_file = next((task_dir / "tests").glob("test_*.py"))
        mgr = WorktreeManager(ctx.local_path, self.config.worktrees_dir)
        return run_mutation_testing(
            task_slug=task_dir.name,
            base_commit=ctx.base_commit,
            patch_diff=patch_diff,
            test_filename=test_file.name,
            test_code=test_file.read_text(encoding="utf-8"),
            fail_to_pass_nodes=fail_nodes,
            adapter=self.adapter,
            worktree_mgr=mgr,
        )

    def compile_report(self, report: PipelineRunReport) -> dict[str, Path]:
        write_json_atomic(self._ckpt_path("run_report.json"), report.model_dump(mode="json"))
        return compile_evidence_bundle(
            report=report,
            evidence_dir=self.config.evidence_dir,
            models_doc_path=self.config.project_root / "documentation" / "MODELS_AND_TOOLS.md",
            telemetry_path=self.config.telemetry_path,
        )

    def run_all(self, *, strict_diversity: bool = True) -> PipelineRunReport:
        """Execute full closed-loop pipeline Stages 1-8 and compile D3/R14 evidence."""
        ctx = self.run_ingest()
        proposals = self.run_ideate(ctx, strict=strict_diversity)
        gates: list[GateResult] = []
        synth_attempts: dict[str, int] = {}

        for proposal in proposals:
            task_dir, spec, synth, _ = self.generate_task(proposal, ctx)
            synth_attempts[proposal.task_slug] = synth.repair_attempts
            gate = self.validate_and_mutate_task(task_dir, ctx, spec=spec, synthesis=synth)
            gates.append(gate)

        report = PipelineRunReport(
            repo_name=ctx.repo_name,
            base_commit=ctx.base_commit,
            release_tag=ctx.release_tag,
            tasks=gates,
            synthesis_attempts=synth_attempts,
            failures=self.failures,
        )
        self.compile_report(report)
        return report
