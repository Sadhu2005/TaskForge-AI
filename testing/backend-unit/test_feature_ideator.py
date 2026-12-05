"""Backend unit tests for backend.core.feature_ideator (5-axis grounded ideation + backup)."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

from backend.core.config import LLMConfig
from backend.core.feature_ideator import ideate_features
from backend.core.models import RepoContext, VariationAxis
from backend.services.llm_cache import LLMCache
from backend.services.llm_client import LLMClient


def _sample_context() -> RepoContext:
    return RepoContext(
        repo_name="pallets/click",
        repo_url="https://github.com/pallets/click.git",
        base_commit="cf19179e8e2fd54c601378cec9e0d21bb12b6fb1",
        release_tag="8.5.1",
        license_id="BSD-3-Clause",
        local_path="/tmp/click",
        existing_symbol_names=["ParamType", "Option", "Group", "Command", "Context"],
    )


def test_feature_ideator_parses_five_primary_plus_backup_and_passes_diversity_gate(tmp_path: Path) -> None:
    payload = {
        "proposals": [
            {
                "task_slug": "duration-param-type",
                "title": "DurationParamType",
                "axis": VariationAxis.AXIS_1_PARAM_TYPE.value,
                "summary": "Add DurationParamType parsing duration strings.",
                "target_modules": ["src/click/types.py", "src/click/__init__.py"],
                "public_symbols": ["DurationParamType"],
                "rationale": "Additive duration parsing.",
                "difficulty": "medium",
                "is_backup": False,
            },
            {
                "task_slug": "option-constraints",
                "title": "Declarative Option Constraints",
                "axis": VariationAxis.AXIS_2_OPTION_CONSTRAINTS.value,
                "summary": "Add mutually_exclusive_group and requires_options on Option.",
                "target_modules": ["src/click/core.py"],
                "public_symbols": ["Option.mutually_exclusive_group"],
                "rationale": "Declarative constraints.",
                "difficulty": "medium",
                "is_backup": False,
            },
            {
                "task_slug": "group-command-aliases",
                "title": "Group Command Aliases",
                "axis": VariationAxis.AXIS_3_DISPATCH_LIFECYCLE.value,
                "summary": "Add opt-in command aliases on Group.",
                "target_modules": ["src/click/core.py", "src/click/decorators.py"],
                "public_symbols": ["Group.aliases"],
                "rationale": "Dispatch aliases.",
                "difficulty": "medium",
                "is_backup": False,
            },
            {
                "task_slug": "command-schema-export",
                "title": "Command Schema Export",
                "axis": VariationAxis.AXIS_4_INTROSPECTION_FORMATTING.value,
                "summary": "Add Command.export_schema() returning structured JSON dict.",
                "target_modules": ["src/click/formatting.py", "src/click/core.py"],
                "public_symbols": ["Command.export_schema"],
                "rationale": "Structured introspection.",
                "difficulty": "medium",
                "is_backup": False,
            },
            {
                "task_slug": "context-suggestion-recovery",
                "title": "Typo Suggestion & Default Provenance",
                "axis": VariationAxis.AXIS_5_CONTEXT_ERROR_RECOVERY.value,
                "summary": "Add opt-in fuzzy suggestions on unknown subcommands.",
                "target_modules": ["src/click/exceptions.py", "src/click/core.py"],
                "public_symbols": ["NoSuchCommandError"],
                "rationale": "Error recovery.",
                "difficulty": "medium",
                "is_backup": False,
            },
            {
                "task_slug": "byte-size-param-type",
                "title": "ByteSizeParamType Backup",
                "axis": VariationAxis.AXIS_1_PARAM_TYPE.value,
                "summary": "Backup additive ByteSizeParamType.",
                "target_modules": ["src/click/types.py"],
                "public_symbols": ["ByteSizeParamType"],
                "rationale": "Backup candidate.",
                "difficulty": "medium",
                "is_backup": True,
            },
        ]
    }
    fake_sdk = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kw: SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps(payload)))],
                    usage=SimpleNamespace(prompt_tokens=200, completion_tokens=300),
                )
            )
        )
    )
    client = LLMClient(
        config=LLMConfig(provider="openai", model="gpt-4o-mini", api_key="sk-test"),
        cache=LLMCache(tmp_path / "cache"),
        client_override=fake_sdk,
    )

    primary, backups, report = ideate_features(_sample_context(), client)
    assert len(primary) == 5
    assert len(backups) == 1
    assert report.passed is True
    assert {p.axis for p in primary} == set(VariationAxis)
