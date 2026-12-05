"""Isolated git worktree lifecycle manager for genuine git diff synthesis and patch checks."""

from __future__ import annotations

import shutil
import subprocess
import uuid
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from backend.core.fs_utils import normalize_lf, write_lf_text


class WorktreeError(RuntimeError):
    """Raised when git worktree creation, diff extraction, or patch verification fails."""


class WorktreeManager:
    """Manages ephemeral detached git worktrees checked out at a locked base_commit."""

    def __init__(self, repo_path: Path | str, worktrees_root: Path | str) -> None:
        self.repo_path = Path(repo_path).resolve()
        self.worktrees_root = Path(worktrees_root).resolve()
        self.worktrees_root.mkdir(parents=True, exist_ok=True)

    def _run_git(self, args: list[str], cwd: Path | None = None, *, check: bool = True) -> subprocess.CompletedProcess[str]:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(cwd or self.repo_path),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
        )
        if check and proc.returncode != 0:
            raise WorktreeError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.stdout.strip()}")
        return proc

    @contextmanager
    def checkout(self, base_commit: str, *, name: str | None = None) -> Iterator[Path]:
        """Yield a pristine detached worktree at ``base_commit`` and tear it down on exit."""
        wt_name = name or f"wt-{uuid.uuid4().hex[:10]}"
        wt_path = self.worktrees_root / wt_name
        if wt_path.exists():
            self._remove_worktree(wt_path)

        self._run_git(["worktree", "add", "--detach", str(wt_path), base_commit])
        try:
            yield wt_path
        finally:
            self._remove_worktree(wt_path)

    def _remove_worktree(self, wt_path: Path) -> None:
        self._run_git(["worktree", "remove", "--force", str(wt_path)], check=False)
        if wt_path.exists():
            shutil.rmtree(wt_path, ignore_errors=True)
        self._run_git(["worktree", "prune"], check=False)

    def extract_diff(
        self,
        worktree_path: Path,
        *,
        allowed_prefixes: tuple[str, ...] = ("src/",),
    ) -> str:
        """Stage any new files under allowed prefixes and emit a clean LF unified git diff."""
        status_proc = self._run_git(["status", "--porcelain"], cwd=worktree_path)
        for line in status_proc.stdout.splitlines():
            if not line.strip():
                continue
            code = line[:2]
            rel_path = line[3:].strip().strip('"').replace("\\", "/")
            if code == "??" and (not allowed_prefixes or rel_path.startswith(allowed_prefixes)):
                self._run_git(["add", "-N", rel_path], cwd=worktree_path)

        diff_cmd = ["diff", "--binary"]
        if allowed_prefixes:
            diff_cmd.extend(["--", *allowed_prefixes])
        diff_proc = self._run_git(diff_cmd, cwd=worktree_path)
        return normalize_lf(diff_proc.stdout)

    def apply_patch(self, worktree_path: Path, patch_diff: str) -> None:
        """Apply a unified diff to ``worktree_path`` cleanly after verifying with ``--check``."""
        patch_file = worktree_path / ".taskforge_tmp.patch"
        write_lf_text(patch_file, patch_diff)
        try:
            self._run_git(["apply", "--check", str(patch_file)], cwd=worktree_path)
            self._run_git(["apply", str(patch_file)], cwd=worktree_path)
        finally:
            if patch_file.exists():
                patch_file.unlink()

    def verify_patch_applies(self, base_commit: str, patch_diff: str) -> bool:
        """Return True iff ``patch_diff`` applies cleanly to a pristine checkout at ``base_commit``."""
        if not patch_diff.strip():
            return False
        with self.checkout(base_commit, name=f"check-{uuid.uuid4().hex[:8]}") as wt:
            patch_file = wt / ".taskforge_check.patch"
            write_lf_text(patch_file, patch_diff)
            try:
                proc = self._run_git(["apply", "--check", str(patch_file)], cwd=wt, check=False)
                return proc.returncode == 0
            finally:
                if patch_file.exists():
                    patch_file.unlink()
