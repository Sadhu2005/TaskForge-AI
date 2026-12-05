"""Backend unit tests for backend.core.orchestrator (end-to-end stateful pipeline + mutant hardening)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

from backend.core.config import LLMConfig, PipelineConfig
from backend.core.models import GateResult, VariationAxis
from backend.core.orchestrator import PipelineOrchestrator
from backend.services.llm_cache import LLMCache
from backend.services.llm_client import LLMClient


def _init_fixture_click_repo(repo: Path) -> str:
    (repo / "src" / "click").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "src" / "click" / "__init__.py").write_text(
        "from .types import ParamType as ParamType\n",
        encoding="utf-8",
        newline="\n",
    )
    (repo / "src" / "click" / "types.py").write_text(
        "class ParamType:\n    def convert(self, v, p, c):\n        return v\n",
        encoding="utf-8",
        newline="\n",
    )
    (repo / "tests" / "test_basic.py").write_text(
        "import click\n\ndef test_base():\n    assert click.ParamType().convert(1, None, None) == 1\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@taskforge.ai"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "TF"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True, capture_output=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def test_orchestrator_runs_full_pipeline_with_checkpoint_and_mocked_harbor(tmp_path: Path) -> None:
    origin = tmp_path / "origin"
    sha = _init_fixture_click_repo(origin)

    ideation_resp = {
        "proposals": [
            {
                "task_slug": "pos-int-type",
                "title": "PositiveIntParamType",
                "axis": VariationAxis.AXIS_1_PARAM_TYPE.value,
                "summary": "Add PositiveIntParamType rejecting <= 0",
                "target_modules": ["src/click/types.py", "src/click/__init__.py"],
                "public_symbols": ["PositiveIntParamType"],
                "rationale": "Positive int parsing",
                "difficulty": "easy",
                "is_backup": False,
            }
        ]
    }
    spec_resp = {
        "context_summary": "Click ParamType hierarchy in src/click/types.py.",
        "objective": "Add PositiveIntParamType rejecting integers <= 0.",
        "acceptance_criteria": [
            "Export PositiveIntParamType in click and click.types.",
            "Raise ValueError when value <= 0; return int(value) when > 0.",
        ],
        "examples": ["PositiveIntParamType().convert('5', None, None) == 5"],
    }
    synth_resp = {
        "edits": [
            {
                "file_path": "src/click/types.py",
                "content": (
                    "class ParamType:\n    def convert(self, v, p, c):\n        return v\n\n"
                    "class PositiveIntParamType(ParamType):\n"
                    "    def convert(self, v, p, c):\n"
                    "        num = int(v)\n"
                    "        if num <= 0:\n"
                    "            raise ValueError('must be positive')\n"
                    "        if num > 10000:\n"
                    "            raise ValueError('too large')\n"
                    "        return num\n"
                ),
            },
            {
                "file_path": "src/click/__init__.py",
                "content": (
                    "from .types import ParamType as ParamType\n"
                    "from .types import PositiveIntParamType as PositiveIntParamType\n"
                ),
            },
        ]
    }
    test_resp = {
        "test_code": (
            "import pytest\nimport click\n\n"
            "def test_positive_valid():\n"
            "    assert click.PositiveIntParamType().convert('1', None, None) == 1\n"
            "    assert click.PositiveIntParamType().convert('10000', None, None) == 10000\n\n"
            "def test_positive_invalid():\n"
            "    with pytest.raises(ValueError):\n"
            "        click.PositiveIntParamType().convert('0', None, None)\n"
            "    with pytest.raises(ValueError):\n"
            "        click.PositiveIntParamType().convert('10001', None, None)\n"
        )
    }

    def fake_create(**kw):
        sys_p = kw["messages"][0]["content"]
        if "Propose 5 substantively different" in sys_p:
            body = json.dumps(ideation_resp)
        elif "feature specifications" in sys_p:
            body = json.dumps(spec_resp)
        elif "reference solutions" in sys_p:
            body = json.dumps(synth_resp)
        else:
            body = json.dumps(test_resp)
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=body))],
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=100),
        )

    cfg = PipelineConfig(
        project_root=tmp_path,
        repo_name="pallets/click",
        repo_url=str(origin),
        release_tag="8.5.1",
        base_commit=sha,
        llm=LLMConfig(provider="openai", model="gpt-4o-mini", api_key="sk-test"),
        templates_dir=Path("TEMPLATES").resolve(),
        tasks_dir=tmp_path / "tasks",
        cache_dir=tmp_path / "cache",
        worktrees_dir=tmp_path / "wts",
        outputs_dir=tmp_path / "outputs",
        evidence_dir=tmp_path / "evidence",
        repo_cache_dir=tmp_path / "repo_cache",
        telemetry_path=tmp_path / "outputs" / "telemetry.jsonl",
        stability_runs=1,
    )
    client = LLMClient(
        cfg.llm,
        cache=LLMCache(cfg.cache_dir),
        telemetry_path=cfg.telemetry_path,
        client_override=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=fake_create))),
    )

    class _StubValidator:
        def validate_task(self, task_dir: Path, output_dir: Path, *, stability_runs: int = 1) -> GateResult:
            return GateResult(
                task_slug=task_dir.name,
                schema_ok=True,
                lf_ok=True,
                patch_apply_ok=True,
                nop_reward=0.0,
                oracle_reward=1.0,
                stability_rewards=[1.0] * stability_runs,
            )

    orch = PipelineOrchestrator(cfg, llm_client=client, validator=_StubValidator())
    report = orch.run_all(strict_diversity=False)
    assert report.all_tasks_passed is True
    assert len(report.tasks) == 1
    assert report.tasks[0].mutation_kill_rate >= 0.80
    assert (tmp_path / "tasks" / "pos-int-type" / "task.toml").exists()
    assert (tmp_path / "evidence" / "VALIDATION_REPORT.md").exists()
