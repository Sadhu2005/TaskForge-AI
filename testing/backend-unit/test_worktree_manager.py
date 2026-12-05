"""Backend unit tests for backend.core.worktree_manager (isolated git worktree + diff + apply)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from backend.core.worktree_manager import WorktreeManager


def _create_repo(path: Path) -> str:
    (path / "src" / "click").mkdir(parents=True)
    (path / "src" / "click" / "types.py").write_text("class ParamType:\n    pass\n", encoding="utf-8", newline="\n")
    subprocess.run(["git", "init"], cwd=path, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@taskforge.ai"], cwd=path, check=True)
    subprocess.run(["git", "config", "user.name", "TF"], cwd=path, check=True)
    subprocess.run(["git", "add", "."], cwd=path, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=path, check=True, capture_output=True)
    return subprocess.run(["git", "rev-parse", "HEAD"], cwd=path, check=True, capture_output=True, text=True).stdout.strip()


def test_worktree_lifecycle_extract_diff_and_verify_apply_check(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    sha = _create_repo(repo)
    mgr = WorktreeManager(repo_path=repo, worktrees_root=tmp_path / "wts")

    with mgr.checkout(sha, name="feat-test") as wt:
        assert wt.exists()
        target = wt / "src" / "click" / "types.py"
        target.write_text("class ParamType:\n    pass\n\nclass NewType(ParamType):\n    pass\n", encoding="utf-8", newline="\n")
        diff = mgr.extract_diff(wt, allowed_prefixes=("src/",))
        assert "NewType" in diff
        assert "\r\n" not in diff

    # Worktree must be torn down cleanly
    assert not (tmp_path / "wts" / "feat-test").exists()
    # Patch must pass git apply --check on a pristine worktree
    assert mgr.verify_patch_applies(sha, diff) is True
