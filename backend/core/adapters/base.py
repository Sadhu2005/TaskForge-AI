"""Abstract RepoAdapter contract enabling multi-repository Coding Task Factory support."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any


class RepoAdapter(ABC):
    """Pluggable adapter interface for cloning, testing, and packaging a target repository."""

    repo_name: str
    repo_url: str
    release_tag: str
    base_commit: str
    license_id: str
    source_subdir: str

    @abstractmethod
    def discover_pass_to_pass_tests(self, repo_path: Path) -> list[str]:
        """Return deterministic list of baseline test files or node IDs."""

    @abstractmethod
    def run_baseline_tests(self, repo_path: Path, targets: list[str] | None = None) -> tuple[bool, int, float, str]:
        """Run baseline tests in ``repo_path``; return ``(passed, count, duration_sec, output)``."""

    @abstractmethod
    def docker_template_params(self) -> dict[str, Any]:
        """Return template substitution parameters for Dockerfile and task.toml rendering."""

    def source_root(self, repo_path: Path) -> Path:
        """Return the primary source package directory inside ``repo_path``."""
        return repo_path / self.source_subdir
