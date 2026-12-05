"""Backend unit tests for backend.core.solution_synthesizer (self-healing repair loop + clean diff)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

from backend.core.adapters.click_adapter import ClickPythonAdapter
from backend.core.config import LLMConfig
from backend.core.models import FeatureProposal, RepoContext, TaskSpec, VariationAxis
from backend.core.solution_synthesizer import synthesize_solution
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
