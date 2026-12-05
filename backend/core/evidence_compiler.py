"""Stage 8 Evidence Compiler: generates D3 VALIDATION_REPORT.md, metrics.json, and R14 MODELS_AND_TOOLS.md."""

from __future__ import annotations

import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from backend.core.fs_utils import write_json_atomic, write_lf_text
from backend.core.models import PipelineRunReport


def _load_telemetry(telemetry_path: Path | None) -> list[dict]:
    if not telemetry_path or not telemetry_path.exists():
        return []
    records: list[dict] = []
    for line in telemetry_path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            records.append(json.loads(line))
    return records


def render_validation_report_md(report: PipelineRunReport) -> str:
    """Render D3 evidence/VALIDATION_REPORT.md directly from structured GateResult telemetry."""
    lines = [
        "# TaskForge-AI — Validation Report (Deliverable D3)",
        "",
        f"- **Generated (UTC):** `{datetime.now(timezone.utc).isoformat()}`",
        f"- **Target Repository:** `{report.repo_name}` (release `{report.release_tag}`)",
        f"- **Locked `base_commit`:** `{report.base_commit}`",
        f"- **Overall Gate Verdict:** `{'PASS' if report.all_tasks_passed else 'FAIL'}`",
        "",
        "## 1. Per-Task 5-Gate Summary",
        "",
        "| Task Slug | Gate 1 (Schema/LF) | Gate 2 (`nop`) | Gate 3 (`oracle`) | Gate 4 (Stability) | Gate 5 (Mutation Kill) | Verdict |",
        "|-----------|--------------------|----------------|-------------------|--------------------|------------------------|---------|",
    ]
    for task in report.tasks:
        g1 = "PASS" if (task.schema_ok and task.lf_ok and task.patch_apply_ok) else "FAIL"
        nop_s = f"`{task.nop_reward}` ({task.nop_duration_sec}s)"
        ora_s = f"`{task.oracle_reward}` ({task.oracle_duration_sec}s)"
        stab_s = (
            f"{sum(1 for r in task.stability_rewards if r == 1.0)}/{len(task.stability_rewards)} = 1.0"
            if task.stability_rewards
            else "n/a"
        )
        mut_pct = f"{task.mutation_kill_rate * 100:.1f}%"
        if task.mutation_report:
            mut_pct += f" ({task.mutation_report.killed_mutants}/{task.mutation_report.total_mutants})"
        verdict = "PASS" if task.all_passed else "FAIL"
        lines.append(f"| `{task.task_slug}` | {g1} | {nop_s} | {ora_s} | {stab_s} | {mut_pct} | **{verdict}** |")

    lines.extend(["", "## 2. AST Mutation Matrix", ""])
    for task in report.tasks:
        lines.append(f"### `{task.task_slug}`")
        if task.mutation_report and task.mutation_report.mutants:
            lines.append("| Mutant ID | Operator | Location | Status | Duration |")
            lines.append("|-----------|----------|----------|--------|----------|")
            for m in task.mutation_report.mutants:
                status = "KILLED" if m.killed else "SURVIVED"
                lines.append(f"| `{m.mutant_id}` | `{m.operator}` | `{m.file_path}:{m.line}` | **{status}** | {m.duration_sec}s |")
        else:
            lines.append("_No mutation records captured._")
        lines.append("")

    if report.failures:
        lines.extend(["## 3. Captured Pipeline Failures & Automated Fixes", ""])
        for rec in report.failures:
            lines.append(f"- **[{rec.stage} / {rec.task_slug}]** {rec.symptom} -> *Fix:* {rec.fix_applied} (`{rec.outcome}`)")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def render_models_and_tools_md(telemetry_records: list[dict]) -> str:
    """Render strict R14 compliance disclosure documentation/MODELS_AND_TOOLS.md."""
    grouped: dict[tuple[str, str], dict[str, int]] = defaultdict(
        lambda: {"calls": 0, "cache_hits": 0, "prompt_tokens": 0, "completion_tokens": 0}
    )
    for rec in telemetry_records:
        key = (str(rec.get("provider", "unknown")), str(rec.get("model", "unknown")))
        grouped[key]["calls"] += 1
        grouped[key]["cache_hits"] += 1 if rec.get("cache_hit") else 0
        grouped[key]["prompt_tokens"] += int(rec.get("prompt_tokens", 0))
        grouped[key]["completion_tokens"] += int(rec.get("completion_tokens", 0))

    lines = [
        "# Models, Agents, Frameworks & Tools Disclosure (R14 Compliance)",
        "",
        "Every LLM model, coding agent, validation framework, and CLI tool used to build and run TaskForge-AI is explicitly declared below.",
        "",
        "## 1. Pipeline LLM Usage Ledger (Auto-Compiled from Telemetry)",
        "",
        "| Provider | Model ID | Total Calls | Cache Hits | Prompt Tokens | Completion Tokens |",
        "|----------|----------|-------------|------------|---------------|-------------------|",
    ]
    if grouped:
        for (provider, model), stats in sorted(grouped.items()):
            lines.append(
                f"| `{provider}` | `{model}` | {stats['calls']} | {stats['cache_hits']} | "
                f"{stats['prompt_tokens']} | {stats['completion_tokens']} |"
            )
    else:
        lines.append("| `replay/deterministic` | `cached-artifact-mode` | 0 | 0 | 0 | 0 |")

    lines.extend(
        [
            "",
            "## 2. Engineering & Runtime Tools",
            "",
            "| Category | Tool / Package | Version / Role |",
            "|----------|----------------|----------------|",
            "| Evaluation Framework | `harbor` | `0.25.0` (Docker container build + `nop`/`oracle` verifier) |",
            "| Container Engine | Docker Desktop (Linux engine) | `29.9.x` isolated container execution |",
            "| Language Runtime | Python | `3.12.10` (`python:3.12-slim` task images) |",
            "| Testing | `pytest` | `9.2.0` (host pipeline tests) / `8.4.1` (Click task containers) |",
            "| Schema Validation | `pydantic` | `2.14.x` (domain models + Harbor `TaskConfig`) |",
            "| LLM SDK | `openai` | `3.65.x` (provider-agnostic OpenAI-compatible client) |",
            "| Governance & Hooks | Node.js | `22.x` (`workboard.mjs`, `validate-agent-governance.mjs`, `node:test`) |",
            "| Coding Assistant | Cursor IDE Agent | Assisted engineering under workspace governance rules |",
            "",
        ]
    )
    return "\n".join(lines)


def compile_evidence_bundle(
    *,
    report: PipelineRunReport,
    evidence_dir: Path | str,
    models_doc_path: Path | str,
    telemetry_path: Path | str | None = None,
) -> dict[str, Path]:
    """Write VALIDATION_REPORT.md, metrics.json, and MODELS_AND_TOOLS.md atomically with LF."""
    ev_dir = Path(evidence_dir)
    ev_dir.mkdir(parents=True, exist_ok=True)
    telemetry = _load_telemetry(Path(telemetry_path) if telemetry_path else None)

    val_path = write_lf_text(ev_dir / "VALIDATION_REPORT.md", render_validation_report_md(report))
    metrics_payload = report.model_dump(mode="json")
    metrics_payload["all_tasks_passed"] = report.all_tasks_passed
    metrics_path = write_json_atomic(ev_dir / "metrics.json", metrics_payload)
    models_path = write_lf_text(Path(models_doc_path), render_models_and_tools_md(telemetry))

    return {
        "validation_report": val_path,
        "metrics_json": metrics_path,
        "models_doc": models_path,
    }
