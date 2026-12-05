"""Backend unit tests for backend.core.solution_synthesizer (self-healing repair loop + clean diff)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.core.adapters.click_adapter import ClickPythonAdapter
from backend.core.config import LLMConfig
from backend.core.models import FeatureProposal, RepoContext, TaskSpec, VariationAxis
from backend.core.solution_synthesizer import (
    _apply_structured_edits,
    extract_relevant_source_context,
    synthesize_solution,
)
from backend.core.worktree_manager import WorktreeManager
from backend.services.llm_cache import LLMCache
from backend.services.llm_client import LLMClient


def _init_click_stub_repo(repo: Path) -> str:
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
        "import click\n\ndef test_param_type():\n    assert click.ParamType().convert('a', None, None) == 'a'\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@taskforge.ai"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "TF"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True, capture_output=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()


def test_solution_synthesizer_self_heals_syntax_error_on_second_attempt(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    sha = _init_click_stub_repo(repo)
    bad_response = json.dumps(
        {
            "edits": [
                {
                    "file_path": "src/click/types.py",
                    "content": "class ParamType:\n    def convert(self, v, p, c):\n        return v\n\nclass GoodType(ParamType:\n",
                }
            ]
        }
    )
    good_response = json.dumps(
        {
            "edits": [
                {
                    "file_path": "src/click/types.py",
                    "content": "class ParamType:\n    def convert(self, v, p, c):\n        return v\n\nclass GoodType(ParamType):\n    def convert(self, v, p, c):\n        return str(v).upper()\n",
                },
                {
                    "file_path": "src/click/__init__.py",
                    "content": "from .types import GoodType as GoodType\nfrom .types import ParamType as ParamType\n",
                },
            ]
        }
    )
    responses = [bad_response, good_response]

    def _create(**kw):
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=responses.pop(0)))],
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=100),
        )

    client = LLMClient(
        config=LLMConfig(provider="openai", model="gpt-4o-mini", api_key="sk-test"),
        cache=LLMCache(tmp_path / "cache"),
        client_override=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=_create))),
    )
    proposal = FeatureProposal(
        task_slug="good-type",
        title="GoodType",
        axis=VariationAxis.AXIS_1_PARAM_TYPE,
        summary="Add GoodType",
        target_modules=["src/click/types.py", "src/click/__init__.py"],
        public_symbols=["GoodType"],
        rationale="Additive type",
    )
    spec = TaskSpec(task_slug="good-type", proposal=proposal, instruction_md="# Feature: GoodType\n")
    repo_ctx = RepoContext(
        repo_name="pallets/click",
        repo_url=str(repo),
        base_commit=sha,
        release_tag="8.5.1",
        license_id="BSD-3-Clause",
        local_path=str(repo),
        pass_to_pass_tests=["tests/test_basic.py"],
    )

    result = synthesize_solution(
        spec=spec,
        repo_ctx=repo_ctx,
        adapter=ClickPythonAdapter(repo_url=str(repo), base_commit=sha),
        worktree_mgr=WorktreeManager(repo, tmp_path / "wts"),
        llm_client=client,
        max_repair_attempts=3,
    )
    assert result.repair_attempts == 1
    assert result.local_pytest_passed is True
    assert "GoodType" in result.patch_diff
    assert "src/click/types.py" in result.modified_files


def _build_large_python_module() -> str:
    header = "from __future__ import annotations\n\nimport typing as t\n\nDEFAULT_SENTINEL = object()\n\n"
    filler_blocks = [
        f"class FillerClass{i}:\n"
        + "".join(f"    def noop_{j}(self) -> int:\n        return {i * 100 + j}\n\n" for j in range(12))
        for i in range(65)
    ]
    target_class = (
        "class TargetWidget:\n"
        "    \"\"\"Widget deep inside a large module.\"\"\"\n\n"
        "    def __init__(self, name: str) -> None:\n"
        "        self.name = name\n\n"
        + "".join(f"    def unused_helper_{k}(self) -> int:\n        return {k}\n\n" for k in range(40))
        + "    def to_info_dict(self) -> dict[str, t.Any]:\n"
        "        return {'name': self.name}\n\n"
    )
    tail = "DEFAULT_WIDGET = TargetWidget('default')\n"
    return header + "".join(filler_blocks) + target_class + tail


def test_extract_relevant_source_context_reaches_classes_beyond_12kb() -> None:
    source = _build_large_python_module()
    assert len(source) > 40000
    assert source.find("class TargetWidget:") > 30000

    excerpt = extract_relevant_source_context(
        source,
        spec_text="Extend TargetWidget.__init__ and TargetWidget.to_info_dict with optional tag.",
        public_symbols=["TargetWidget.tag"],
        max_chars=24000,
    )
    assert len(excerpt) <= 24000
    assert "DEFAULT_SENTINEL = object()" in excerpt
    assert "class TargetWidget:" in excerpt
    assert "def __init__(self, name: str) -> None:" in excerpt
    assert "def to_info_dict(self) -> dict[str, t.Any]:" in excerpt
    assert "DEFAULT_WIDGET = TargetWidget('default')" in excerpt


def test_synthesize_solution_live_llm_can_search_replace_deep_class_from_prompt(tmp_path: Path) -> None:
    repo = tmp_path / "large-repo"
    (repo / "src" / "click").mkdir(parents=True)
    (repo / "tests").mkdir()
    large_core = _build_large_python_module()
    (repo / "src" / "click" / "__init__.py").write_text(
        "from .core import TargetWidget as TargetWidget\n",
        encoding="utf-8",
        newline="\n",
    )
    (repo / "src" / "click" / "core.py").write_text(large_core, encoding="utf-8", newline="\n")
    (repo / "tests" / "test_basic.py").write_text(
        "import click\n\ndef test_widget():\n    assert click.TargetWidget('x').to_info_dict() == {'name': 'x'}\n",
        encoding="utf-8",
        newline="\n",
    )
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@taskforge.ai"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "TF"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True, capture_output=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()

    anchor = "    def to_info_dict(self) -> dict[str, t.Any]:\n        return {'name': self.name}"

    def _live_like_create(**kw):
        user_payload = json.loads(kw["messages"][1]["content"])
        excerpt = user_payload["file_excerpts"]["src/click/core.py"]
        assert anchor in excerpt, "Live LLM prompt did not contain deep TargetWidget.to_info_dict anchor!"
        reply = json.dumps(
            {
                "edits": [
                    {
                        "file_path": "src/click/core.py",
                        "search": anchor,
                        "replace": (
                            anchor
                            + "\n\n    def widget_label(self) -> str:\n"
                            "        return f'widget:{self.name}'"
                        ),
                    }
                ]
            }
        )
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=reply))],
            usage=SimpleNamespace(prompt_tokens=200, completion_tokens=80),
        )

    client = LLMClient(
        config=LLMConfig(provider="openai", model="gpt-4o-mini", api_key="sk-test"),
        cache=LLMCache(tmp_path / "cache"),
        client_override=SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=_live_like_create))),
    )
    proposal = FeatureProposal(
        task_slug="widget-label",
        title="TargetWidget.widget_label",
        axis=VariationAxis.AXIS_5_CONTEXT_ERROR_RECOVERY,
        summary="Add TargetWidget.widget_label helper.",
        target_modules=["src/click/core.py"],
        public_symbols=["TargetWidget.widget_label"],
        rationale="Additive method on deep class.",
    )
    spec = TaskSpec(
        task_slug="widget-label",
        proposal=proposal,
        instruction_md="# Feature: TargetWidget.widget_label\nUpdate TargetWidget next to to_info_dict.",
    )
    repo_ctx = RepoContext(
        repo_name="pallets/click",
        repo_url=str(repo),
        base_commit=sha,
        release_tag="8.5.1",
        license_id="BSD-3-Clause",
        local_path=str(repo),
        pass_to_pass_tests=["tests/test_basic.py"],
    )

    result = synthesize_solution(
        spec=spec,
        repo_ctx=repo_ctx,
        adapter=ClickPythonAdapter(repo_url=str(repo), base_commit=sha),
        worktree_mgr=WorktreeManager(repo, tmp_path / "wts"),
        llm_client=client,
        max_repair_attempts=1,
    )
    assert result.repair_attempts == 0
    assert result.local_pytest_passed is True
    assert "def widget_label" in result.patch_diff


def test_apply_structured_edits_normalizes_crlf_and_rejects_empty_search(tmp_path: Path) -> None:
    src = tmp_path / "src" / "click"
    src.mkdir(parents=True)
    target = src / "sample.py"
    target.write_text("a = 1\nb = 2\n", encoding="utf-8", newline="\n")

    _apply_structured_edits(
        tmp_path,
        [{"file_path": "src/click/sample.py", "search": "a = 1\r\nb = 2", "replace": "a = 1\r\nb = 3"}],
    )
    raw = target.read_bytes()
    assert b"\r" not in raw
    assert raw == b"a = 1\nb = 3\n"

    with pytest.raises(ValueError, match="empty"):
        _apply_structured_edits(
            tmp_path,
            [{"file_path": "src/click/sample.py", "search": "", "replace": "x = 0\n"}],
        )
