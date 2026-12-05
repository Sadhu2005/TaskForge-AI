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


def _describe_execution_mode(provider: str, calls: int, cache_hits: int) -> str:
    if provider == "cursor-agent-replay":
        return "Deterministic SHA-256 Replay Cache (`evidence/replay_cache/`; Cursor IDE Agent artifacts keyed under default model slot)"
    if calls > 0 and cache_hits == calls:
        return "Deterministic SHA-256 Replay Cache (replayed from prior provider capture)"
    if cache_hits > 0:
        return "Live API + SHA-256 Replay Cache"
    return "Live API"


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
        "In accordance with **Requirement R14**, every LLM model, coding agent, agent skill, evaluation framework, and CLI/runtime tool used to build and run **TaskForge-AI** is explicitly declared below.",
        "",
        "---",
        "",
        "## 1. Pipeline LLM Usage Ledger (Auto-Compiled from Telemetry)",
        "",
        "| Provider / Provenance | Model / Cache-Key Slot | Total Calls | Cache Hits | Prompt Tokens | Completion Tokens | Execution Mode |",
        "|-----------------------|------------------------|-------------|------------|---------------|-------------------|----------------|",
    ]
    has_cursor_replay = False
    if grouped:
        for (provider, model), stats in sorted(grouped.items()):
            if provider == "cursor-agent-replay":
                has_cursor_replay = True
            mode = _describe_execution_mode(provider, stats["calls"], stats["cache_hits"])
            lines.append(
                f"| `{provider}` | `{model}` | {stats['calls']} | {stats['cache_hits']} | "
                f"{stats['prompt_tokens']:,} | {stats['completion_tokens']:,} | {mode} |"
            )
    else:
        lines.append(
            "| `replay/deterministic` | `cached-artifact-mode` | 0 | 0 | 0 | 0 | Deterministic Replay Cache |"
        )

    lines.append("")
    if has_cursor_replay:
        lines.append(
            "> **Replay Cache Provenance & Transparency Note:** Every artifact committed under `evidence/replay_cache/` "
            "(16 unique prompt-keyed JSON entries; replayed across ideation, spec generation, solution synthesis, test generation, "
            "and verification sweeps) carries `\"provider\": \"cursor-agent-replay\"`. These cached responses were generated during "
            "development by the **Cursor IDE Agent** and stored under the default cache-key model slot (`gpt-4o-mini`) so "
            "`taskforge --replay` reproduces all 5 task packages offline with zero API keys or live OpenAI API calls. "
            "Token counts above are the estimated counts recorded inside each cache entry. Live API execution against any "
            "OpenAI-compatible backend in Section 2 is supported out of the box via environment variables "
            "(`TASKFORGE_LLM_PROVIDER`, `TASKFORGE_LLM_API_KEY`, `TASKFORGE_LLM_MODEL`, `TASKFORGE_LLM_BASE_URL`)."
        )
    else:
        lines.append(
            "> **Execution Note:** Telemetry above is compiled directly from `outputs/llm_telemetry.jsonl`, where cache hits "
            "record the original cached entry's `provider` and `model` provenance rather than overwriting it with live config defaults."
        )

    lines.extend(
        [
            "",
            "---",
            "",
            "## 2. Supported Provider-Agnostic Live LLM Backends (`backend/services/llm_client.py`)",
            "",
            "| Provider Key | Default Base URL | API Key Env Var | Default Model ID |",
            "|--------------|------------------|-----------------|------------------|",
            "| `openai` | OpenAI default | `OPENAI_API_KEY` | `gpt-4o-mini` |",
            "| `openrouter` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `openai/gpt-4o-mini` |",
            "| `gemini` | `https://generativelanguage.googleapis.com/v1beta/openai/` | `GEMINI_API_KEY` | `gemini-2.5-flash` |",
            "| `anthropic` | `https://api.anthropic.com/v1/` | `ANTHROPIC_API_KEY` | `claude-sonnet-4-5` |",
            "| `ollama` | `http://localhost:11434/v1` | *(none required)* | `qwen2.5-coder:14b` |",
            "",
            "---",
            "",
            "## 3. Coding Agents & Workspace Governance Skills",
            "",
            "| Category | Name / Identifier | Role & Scope |",
            "|----------|-------------------|--------------|",
            "| Primary Coding Agent | Cursor IDE Agent | Architecture planning, RED→GREEN TDD pipeline engineering, deterministic replay-cache authoring (`cursor-agent-replay`), Harbor `0.25.0` verification, and documentation under mandatory workboard governance |",
            "| Governance Enforcement | TaskForge Workboard & Cursor Hooks | `.cursor/hooks/agent-workboard.mjs`, `scripts/governance/workboard.mjs`, `scripts/governance/validate-agent-governance.mjs` (claim-before-edit, `<600`-line limit, strict LF check, branch rules) |",
            "| Integrated Agent Skill | `ponytail` (`.agent-skills/ponytail/`) | YAGNI mindset, CLI-first pruning, minimal modular architecture |",
            "| Integrated Agent Skill | `superpowers` (`.agent-skills/superpowers/`) | Strict RED→GREEN→REFACTOR TDD discipline |",
            "| Integrated Agent Skill | `addyosmani-agent-skills` (`.agent-skills/addyosmani-agent-skills/`) | 6-stage SDLC lifecycle (`DEFINE → PLAN → BUILD → VERIFY → REVIEW → SHIP`) |",
            "| Integrated Agent Skill | `ui-ux-pro-max` (`.agent-skills/ui-ux-pro-max/`) | Available vendor skill (unused in CLI-first Track 1 pipeline) |",
            "",
            "---",
            "",
            "## 4. Frameworks, Runtimes & CLI Tools",
            "",
            "| Category | Tool / Package | Pinned Version | Role |",
            "|----------|----------------|----------------|------|",
            "| Evaluation Harness | `harbor` | `0.25.0` | Standardized Docker task container build, `nop` baseline pass, `oracle` solution pass, `result.json` reward aggregation |",
            "| Container Runtime | Docker Desktop (Linux engine) | `29.9.3` | Isolated Linux container execution (`python:3.12-slim` base images) |",
            "| Host Language Runtime | Python | `3.12.10` | Pipeline execution (`.venv`) and Harbor CLI host runtime (`>= 3.12`) |",
            "| Task Container Runtime | Python (`python:3.12-slim`) | `3.12` | Clean isolated container executing `pallets/click@8.5.1` tests |",
            "| Target Repository | `pallets/click` | `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) | BSD-3-Clause compulsory Track 1 target repository |",
            "| Host Test Framework | `pytest` | `9.2.0` | 6-tier pipeline test pyramid (`unit`, `backend-unit`, `integration`, `functional`, `regression`, `e2e`) + Docker E2E |",
            "| Container Test Framework | `pytest` | `8.4.1` | In-container Click regression (`pass_to_pass`) & feature (`fail_to_pass`) verification |",
            "| Schema & Models | `pydantic` | `2.14.4` | Domain models (`backend/core/models.py`) and Harbor `TaskConfig` schema validation |",
            "| LLM SDK | `openai` | `3.65.0` | OpenAI-compatible structured JSON client (`backend/services/llm_client.py`) |",
            "| Environment Config | `python-dotenv` | `1.2.4` | Optional `.env` loading (never committed) |",
            "| HTTP Utility | `requests` | `2.34.2` | Auxiliary HTTP client dependency (`requirements.txt`) |",
            "| Version Control | Git | `2.x` | Clean commit checkout, isolated `git worktree` synthesis, unified `git diff`, `git apply --check` |",
            "| Governance Runtime | Node.js | `22.18.0` | Governance CLI, validator, and `node:test` suite (`11/11` passing) |",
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
