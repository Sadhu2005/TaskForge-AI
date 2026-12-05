"""Backend unit tests for backend.core.repo_ingest using a real local temp git repo."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from backend.core.adapters.click_adapter import ClickPythonAdapter
from backend.core.repo_ingest import RepoIngestError, ingest_repository


def _init_sample_git_repo(repo_dir: Path) -> str:
    (repo_dir / "src" / "click").mkdir(parents=True)
    (repo_dir / "tests").mkdir()
    (repo_dir / "src" / "click" / "__init__.py").write_text(
        "from .types import ParamType as ParamType\n",
        encoding="utf-8",
    )
    (repo_dir / "src" / "click" / "types.py").write_text(
        "class ParamType:\n    def convert(self, v, p, c):\n        return v\n",
        encoding="utf-8",
    )
    (repo_dir / "tests" / "test_basic.py").write_text(
        "def test_smoke():\n    assert 1 + 1 == 2\n",
        encoding="utf-8",
    )
    subprocess.run(["git", "init"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "test@taskforge.ai"], cwd=repo_dir, check=True)
    subprocess.run(["git", "config", "user.name", "TaskForge Test"], cwd=repo_dir, check=True)
    subprocess.run(["git", "add", "."], cwd=repo_dir, check=True)
    subprocess.run(["git", "commit", "-m", "Initial baseline commit"], cwd=repo_dir, check=True, capture_output=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo_dir, check=True, capture_output=True, text=True).stdout.strip()
    return sha


def test_ingest_repository_builds_context_and_runs_baseline_pytest(tmp_path: Path) -> None:
    origin_repo = tmp_path / "origin"
    sha = _init_sample_git_repo(origin_repo)
    clone_dir = tmp_path / "workspace"

    ctx = ingest_repository(
        adapter=ClickPythonAdapter(repo_url=str(origin_repo), base_commit=sha, release_tag="test-1.0"),
        checkout_dir=clone_dir,
        run_tests=True,
    )
    assert ctx.base_commit == sha
    assert "ParamType" in ctx.existing_symbol_names
    assert ctx.pass_to_pass_tests == ["tests/test_basic.py"]
    assert ctx.baseline_passed_count >= 1
    assert "Initial baseline commit" in ctx.recent_commit_subjects


def test_ingest_repository_rejects_dirty_checkout(tmp_path: Path) -> None:
    origin_repo = tmp_path / "origin"
    sha = _init_sample_git_repo(origin_repo)
    clone_dir = tmp_path / "workspace"

    ingest_repository(
        adapter=ClickPythonAdapter(repo_url=str(origin_repo), base_commit=sha, release_tag="test-1.0"),
        checkout_dir=clone_dir,
        run_tests=False,
    )
    (clone_dir / "dirty.txt").write_text("untracked", encoding="utf-8")

    with pytest.raises(RepoIngestError, match="dirty"):
        ingest_repository(
            adapter=ClickPythonAdapter(repo_url=str(origin_repo), base_commit=sha, release_tag="test-1.0"),
            checkout_dir=clone_dir,
            run_tests=False,
        )
