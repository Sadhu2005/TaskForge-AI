"""Backend unit tests for backend.core.evidence_compiler (D3 report + R14 models ledger)."""

from __future__ import annotations

import json
from pathlib import Path

from backend.core.evidence_compiler import compile_evidence_bundle, render_models_and_tools_md
from backend.core.models import (
    FailureRecord,
    GateResult,
    MutantOutcome,
    MutationReport,
    PipelineRunReport,
)


def test_compile_evidence_bundle_writes_validation_report_metrics_and_models_doc(tmp_path: Path) -> None:
    telemetry = tmp_path / "telemetry.jsonl"
    telemetry.write_text(
        json.dumps(
            {
                "timestamp": "2026-12-05T10:00:00Z",
                "stage": "ideate",
                "provider": "openai",
                "model": "gpt-4o-mini",
                "cache_hit": False,
                "prompt_tokens": 500,
                "completion_tokens": 250,
                "duration_sec": 1.2,
            }
        )
        + "\n",
        encoding="utf-8",
    )

    mut_report = MutationReport(
        task_slug="duration-param-type",
        mutants=[
            MutantOutcome(mutant_id="m1", operator="boundary_shift", file_path="src/click/types.py", line=42, killed=True),
            MutantOutcome(mutant_id="m2", operator="remove_raise", file_path="src/click/types.py", line=44, killed=True),
        ],
    )
    report = PipelineRunReport(
        repo_name="pallets/click",
        base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        release_tag="8.5.1",
        tasks=[
            GateResult(
                task_slug="duration-param-type",
                schema_ok=True,
                nop_reward=0.0,
                oracle_reward=1.0,
                nop_duration_sec=12.4,
                oracle_duration_sec=10.1,
                stability_rewards=[1.0, 1.0, 1.0],
                mutation_kill_rate=1.0,
                mutation_report=mut_report,
            )
        ],
        failures=[
            FailureRecord(
                stage="docker-baseline",
                task_slug="pipeline",
                symptom="24 test_echo_via_pager tests failed",
                root_cause="python:3.12-slim omits less binary",
                fix_applied="Added less to apt-get install in TEMPLATES/Dockerfile.template",
            )
        ],
    )

    paths = compile_evidence_bundle(
        report=report,
        evidence_dir=tmp_path / "evidence",
        models_doc_path=tmp_path / "documentation" / "MODELS_AND_TOOLS.md",
        telemetry_path=telemetry,
    )
    val_md = paths["validation_report"].read_text(encoding="utf-8")
    models_md = paths["models_doc"].read_text(encoding="utf-8")
    metrics = json.loads(paths["metrics_json"].read_text(encoding="utf-8"))

    assert "duration-param-type" in val_md
    assert "0.0" in val_md and "1.0" in val_md
    assert "100.0%" in val_md
    assert "gpt-4o-mini" in models_md
    assert metrics["all_tasks_passed"] is True


def test_render_models_and_tools_discloses_replay_cache_provenance() -> None:
    md = render_models_and_tools_md(
        [
            {
                "stage": "ideate",
                "provider": "cursor-agent-replay",
                "model": "gpt-4o-mini",
                "cache_hit": True,
                "prompt_tokens": 1000,
                "completion_tokens": 500,
            }
        ]
    )
    assert "| `cursor-agent-replay` |" in md
    assert "| `openai` | `gpt-4o-mini` |" not in md
    assert "Cursor IDE Agent" in md
    assert "default cache-key model slot" in md
    assert "python-dotenv" in md and "1.2.4" in md
    assert "requests" in md and "2.34.2" in md
    assert "ollama" in md and "openrouter" in md
