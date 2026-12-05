"""Backend unit tests for backend.core.test_generator (AST safety + RED baseline + GREEN patched)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.core.adapters.click_adapter import ClickPythonAdapter
from backend.core.config import LLMConfig
from backend.core.models import FeatureProposal, RepoContext, SynthesisResult, TaskSpec, VariationAxis
from backend.core.test_generator import check_test_code_safety, extract_test_node_ids, generate_feature_tests
from backend.core.worktree_manager import WorktreeManager
from backend.services.llm_cache import LLMCache
from backend.services.llm_client import LLMClient


def test_check_test_code_safety_blocks_network_and_credential_imports() -> None:
    unsafe = "import requests\nimport os\ndef test_net():\n    return os.environ['OPENAI_API_KEY']\n"
    violations = check_test_code_safety(unsafe)
    assert any("requests" in v for v in violations)
    assert any("OPENAI_API_KEY" in v for v in violations)


def test_extract_test_node_ids_handles_functions_and_classes() -> None:
    code = (
        "def test_alpha():\n    assert True\n\n"
        "class TestBeta:\n"
        "    def test_one(self):\n        assert True\n"
        "    def helper(self):\n        pass\n"
    )
    nodes = extract_test_node_ids(code, "tests/test_sample.py")
    assert nodes == [
        "tests/test_sample.py::test_alpha",
        "tests/test_sample.py::TestBeta::test_one",
    ]


def test_generate_feature_tests_verifies_red_on_base_and_green_on_patch(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "src" / "click").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "src" / "click" / "__init__.py").write_text("X = 1\n", encoding="utf-8", newline="\n")
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@taskforge.ai"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "TF"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True, capture_output=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()

    mgr = WorktreeManager(repo, tmp_path / "wts")
    with mgr.checkout(sha, name="mkpatch") as wt:
        (wt / "src" / "click" / "__init__.py").write_text("X = 1\n\ndef double(v):\n    return v * 2\n", encoding="utf-8", newline="\n")
        patch_diff = mgr.extract_diff(wt)

    test_code = (
        "import click\n\n"
        "def test_double_positive():\n"
        "    assert click.double(3) == 6\n\n"
        "def test_double_zero():\n"
        "    assert click.double(0) == 0\n"
    )
    fake_sdk = SimpleNamespace(
        chat=SimpleNamespace(
            completions=SimpleNamespace(
                create=lambda **kw: SimpleNamespace(
                    choices=[SimpleNamespace(message=SimpleNamespace(content=json.dumps({"test_code": test_code})))],
                    usage=SimpleNamespace(prompt_tokens=80, completion_tokens=80),
                )
            )
        )
    )
    client = LLMClient(
        config=LLMConfig(provider="openai", model="gpt-4o-mini", api_key="sk-test"),
        cache=LLMCache(tmp_path / "cache"),
        client_override=fake_sdk,
    )
    proposal = FeatureProposal(
        task_slug="double-helper",
        title="Double Helper",
        axis=VariationAxis.AXIS_1_PARAM_TYPE,
        summary="Add click.double",
        target_modules=["src/click/__init__.py"],
        public_symbols=["double"],
        rationale="Simple helper",
    )
    spec = TaskSpec(task_slug="double-helper", proposal=proposal, instruction_md="# Feature: Double\n")
    synth = SynthesisResult(task_slug="double-helper", patch_diff=patch_diff, modified_files=["src/click/__init__.py"])
    ctx = RepoContext(
        repo_name="pallets/click",
        repo_url=str(repo),
        base_commit=sha,
        release_tag="8.5.1",
        license_id="BSD-3-Clause",
        local_path=str(repo),
    )

    suite = generate_feature_tests(
        spec=spec,
        synthesis=synth,
        repo_ctx=ctx,
        adapter=ClickPythonAdapter(repo_url=str(repo), base_commit=sha),
        worktree_mgr=mgr,
        llm_client=client,
    )
    assert suite.baseline_red_verified is True
    assert suite.patched_green_verified is True
    assert suite.fail_to_pass_nodes == [
        "tests/test_double_helper.py::test_double_positive",
        "tests/test_double_helper.py::test_double_zero",
    ]
