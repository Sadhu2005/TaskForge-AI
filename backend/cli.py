"""TaskForge-AI CLI entrypoint (`taskforge`)."""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Mapping, Sequence
from pathlib import Path

from backend.core.config import load_config
from backend.core.fs_utils import read_json
from backend.core.models import PipelineRunReport
from backend.core.orchestrator import PipelineOrchestrator


def build_parser() -> argparse.ArgumentParser:
    """Build the top-level CLI parser for TaskForge-AI."""
    parser = argparse.ArgumentParser(
        prog="taskforge",
        description="TaskForge-AI — Automated Harbor 0.25.x Coding Task Factory",
    )
    parser.add_argument("--project-root", type=Path, default=None, help="Workspace root directory")
    parser.add_argument("--replay", action="store_true", help="Serve all LLM calls offline from SHA-256 disk cache")
    parser.add_argument("--dry-run", action="store_true", help="Skip Docker Harbor execution and report planned steps")

    sub = parser.add_subparsers(dest="command", required=True)

    p_ingest = sub.add_parser("ingest", help="Clone/checkout locked target repo, scan AST, verify baseline pytest")
    p_ingest.add_argument("--skip-tests", action="store_true", help="Skip running baseline pytest during ingest")

    p_ideate = sub.add_parser("ideate", help="Generate 5 orthogonal feature proposals + backup candidate")
    p_ideate.add_argument("--non-strict", action="store_true", help="Allow fewer than 5 axes (for debugging)")

    p_gen = sub.add_parser("generate", help="Generate Harbor task packages from ideated proposals")
    p_gen.add_argument("--slug", type=str, default=None, help="Generate only a single task by slug")

    p_val = sub.add_parser("validate", help="Run Harbor 0.25.0 Gates 1-5 on generated task package(s)")
    p_val.add_argument("--task", type=Path, default=None, help="Specific task directory (default: all under tasks/)")
    p_val.add_argument("--stability-runs", type=int, default=None, help="Override oracle stability run count")

    p_mut = sub.add_parser("mutate", help="Run Gate 5 diff-scoped AST mutation testing on a task")
    p_mut.add_argument("--task", type=Path, default=None, help="Specific task directory (default: all under tasks/)")

    sub.add_parser("report", help="Compile D3 VALIDATION_REPORT.md, metrics.json, and R14 MODELS_AND_TOOLS.md")

    p_all = sub.add_parser("run-all", help="Execute complete closed-loop pipeline Stages 1-8")
    p_all.add_argument("--non-strict", action="store_true", help="Allow fewer than 5 axes (for fixture testing)")

    return parser


def _iter_task_dirs(tasks_root: Path, explicit: Path | None) -> list[Path]:
    if explicit:
        return [explicit.resolve()]
    if not tasks_root.exists():
        return []
    return sorted(p for p in tasks_root.iterdir() if p.is_dir() and (p / "task.toml").exists())


def main(argv: Sequence[str] | None = None, *, env: Mapping[str, str] | None = None) -> int:
    """CLI main entry returning POSIX exit code."""
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)
    cfg = load_config(project_root=args.project_root, env=env)
    if args.replay:
        cfg.replay_mode = True
    if args.dry_run:
        cfg.dry_run = True

    orch = PipelineOrchestrator(cfg)

    if args.command == "ingest":
        ctx = orch.run_ingest(run_tests=not args.skip_tests)
        print(json.dumps({"repo": ctx.repo_name, "base_commit": ctx.base_commit, "symbols": len(ctx.existing_symbol_names), "pass_to_pass": len(ctx.pass_to_pass_tests)}, indent=2))
        return 0

    if args.command == "ideate":
        proposals = orch.run_ideate(strict=not args.non_strict)
        print(json.dumps([p.model_dump(mode="json") for p in proposals], indent=2))
        return 0

    if args.command == "generate":
        ctx = orch.load_repo_context()
        proposals = orch.load_proposals()
        if args.slug:
            proposals = [p for p in proposals if p.task_slug == args.slug]
        created = []
        for prop in proposals:
            task_dir, _, _, _ = orch.generate_task(prop, ctx)
            created.append(str(task_dir))
        print(json.dumps({"generated": created}, indent=2))
        return 0

    if args.command == "validate":
        if args.stability_runs is not None:
            cfg.stability_runs = args.stability_runs
        ctx = orch.load_repo_context()
        results = []
        for tdir in _iter_task_dirs(cfg.tasks_dir, args.task):
            if cfg.dry_run:
                results.append({"task_slug": tdir.name, "dry_run": True})
            else:
                gate = orch.validate_and_mutate_task(tdir, ctx, allow_harden=False)
                results.append(gate.model_dump(mode="json"))
        print(json.dumps({"results": results}, indent=2))
        if not cfg.dry_run and any(not r.get("schema_ok") or r.get("errors") for r in results):
            return 1
        return 0

    if args.command == "mutate":
        ctx = orch.load_repo_context()
        reports = []
        for tdir in _iter_task_dirs(cfg.tasks_dir, args.task):
            rep = orch.run_mutation_only(tdir, ctx)
            reports.append({"task_slug": rep.task_slug, "kill_rate": rep.kill_rate, "killed": rep.killed_mutants, "total": rep.total_mutants})
        print(json.dumps({"mutation_reports": reports}, indent=2))
        return 0

    if args.command == "report":
        report_path = cfg.outputs_dir / "run_report.json"
        if report_path.exists():
            run_report = PipelineRunReport.model_validate(read_json(report_path))
        else:
            run_report = PipelineRunReport(repo_name=cfg.repo_name, base_commit=cfg.base_commit, release_tag=cfg.release_tag)
        paths = orch.compile_report(run_report)
        print(json.dumps({k: str(v) for k, v in paths.items()}, indent=2))
        return 0

    if args.command == "run-all":
        if cfg.dry_run:
            print(json.dumps({"dry_run": True, "repo": cfg.repo_name, "base_commit": cfg.base_commit, "replay": cfg.replay_mode}, indent=2))
            return 0
        run_report = orch.run_all(strict_diversity=not args.non_strict)
        print(json.dumps({"all_tasks_passed": run_report.all_tasks_passed, "tasks": len(run_report.tasks)}, indent=2))
        return 0 if run_report.all_tasks_passed else 1

    return 1


if __name__ == "__main__":
    sys.exit(main())
