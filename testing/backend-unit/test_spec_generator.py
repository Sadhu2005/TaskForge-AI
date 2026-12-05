"""Backend unit tests for backend.core.spec_generator and instruction.md anti-leakage linter."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.core.config import LLMConfig
from backend.core.models import FeatureProposal, RepoContext, VariationAxis
from backend.core.spec_generator import generate_task_spec, lint_instruction_markdown
from backend.services.llm_cache import LLMCache
from backend.services.llm_client import LLMClient


def _sample_proposal() -> FeatureProposal:
    return FeatureProposal(
        task_slug="duration-param-type",
        title="DurationParamType",
        axis=VariationAxis.AXIS_1_PARAM_TYPE,
        summary="Add additive DurationParamType parsing human durations.",
        target_modules=["src/click/types.py", "src/click/__init__.py"],
        public_symbols=["DurationParamType"],
        rationale="Typed durations.",
    )


def test_lint_instruction_rejects_solution_leakage_and_network_mentions() -> None:
    leaky = """# Feature: Duration
## Context
repo
## Objective
See solution/patch.diff and call https://api.example.com with API_KEY.
## Public API & Requirements
- Parse durations
## Constraints
- Additive
## Examples
```python
DurationParamType()
```
## Verification Guidance
Run pytest.
## Definition of Done
All pass.
"""
    errors = lint_instruction_markdown(leaky)
    assert any("leak" in e.lower() for e in errors)
    assert any("network" in e.lower() or "credential" in e.lower() for e in errors)


def test_generate_task_spec_produces_clean_instruction_markdown(tmp_path: Path) -> None:
    payload = {
        "context_summary": "Click defines reusable ParamType classes in src/click/types.py.",
        "objective": "Introduce an additive DurationParamType converting strings like '1h30m' into datetime.timedelta.",
        "acceptance_criteria": [
            "Export DurationParamType from click.types and click.",
            "Support ms, s, m, h, d units and compound expressions like '2m30s'.",
            "Reject negative or invalid strings by calling self.fail() raising BadParameter.",
        ],
        "examples": [
            "DurationParamType().convert('1h30m', None, None) == timedelta(hours=1, minutes=30)"
        ],
    }
    fake_sdk = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kw: SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))],
                    usage=SimpleNamespace(prompt_tokens=150, completion_tokens=200),
                )
            )
        )
    )
    client = LLMClient(
        config=LLMConfig(provider="openai", model="gpt-4o-mini", api_key="sk-test"),
        cache=LLMCache(tmp_path / "cache"),
        client_override=fake_sdk,
    )
    ctx = RepoContext(
        repo_name="pallets/click",
        repo_url="https://github.com/pallets/click.git",
        base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        release_tag="8.5.1",
        license_id="BSD-3-Clause",
        local_path="/tmp/click",
    )

    spec = generate_task_spec(
        _sample_proposal(),
        ctx,
        client,
        template_path=Path("TEMPLATES/instruction.md.template"),
    )
    assert spec.task_slug == "duration-param-type"
    assert lint_instruction_markdown(spec.instruction_md) == []
    assert "DurationParamType" in spec.instruction_md
    assert "solution/patch.diff" not in spec.instruction_md
    assert len(spec.acceptance_criteria) == 3
