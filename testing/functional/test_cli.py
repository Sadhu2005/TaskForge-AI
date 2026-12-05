"""Functional tests for backend.cli (`taskforge` CLI subcommands and --replay / --dry-run flags)."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path

from backend.cli import build_parser, main
from backend.core.config import CLICK_BASE_COMMIT


def test_cli_parser_exposes_all_required_subcommands_and_flags() -> None:
    parser = build_parser()
    for sub in ("ingest", "ideate", "generate", "validate", "mutate", "report", "run-all"):
        args = parser.parse_args(["--replay", "--dry-run", sub])
        assert args.command == sub
        assert args.replay is True
        assert args.dry_run is True


def test_cli_ingest_and_dry_run_against_fixture_repo(tmp_path: Path, capsys) -> None:
    repo = tmp_path / "origin"
    (repo / "src" / "click").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "src" / "click" / "__init__.py").write_text("VALUE = 1\n", encoding="utf-8", newline="\n")
    (repo / "tests" / "test_basic.py").write_text("def test_ok(): assert True\n", encoding="utf-8", newline="\n")
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@taskforge.ai"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "TF"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True, capture_output=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()

    env_overrides = {
        "TASKFORGE_REPO_URL": str(repo),
        "TASKFORGE_BASE_COMMIT": sha,
        "TASKFORGE_REPO_CACHE_DIR": str(tmp_path / "repo_cache"),
        "TASKFORGE_OUTPUTS_DIR": str(tmp_path / "outputs"),
        "TASKFORGE_TASKS_DIR": str(tmp_path / "tasks"),
        "TASKFORGE_EVIDENCE_DIR": str(tmp_path / "evidence"),
        "TASKFORGE_CACHE_DIR": str(tmp_path / "cache"),
        "TASKFORGE_WORKTREES_DIR": str(tmp_path / "wts"),
    }
    rc = main(["--project-root", str(tmp_path), "ingest"], env=env_overrides)
    assert rc == 0
    captured = capsys.readouterr().out
    assert sha in captured
    assert (tmp_path / "outputs" / "repo_context.json").exists()
    data = json.loads((tmp_path / "outputs" / "repo_context.json").read_text(encoding="utf-8"))
    assert data["base_commit"] == sha
    assert len(CLICK_BASE_COMMIT) == 40
