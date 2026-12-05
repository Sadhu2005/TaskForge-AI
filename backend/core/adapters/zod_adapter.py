"""Documented extension stub for colinhacks/zod (TypeScript / Vitest)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.core.adapters.base import RepoAdapter


class ZodAdapter(RepoAdapter):
    """Extension stub illustrating how TaskForge-AI generalizes to colinhacks/zod."""

    def __init__(self) -> None:
        self.repo_name = "colinhacks/zod"
        self.repo_url = "https://github.com/colinhacks/zod.git"
        self.release_tag = "v3.24.2"
        self.base_commit = "0" * 40
        self.license_id = "MIT"
        self.source_subdir = "src"

    def discover_pass_to_pass_tests(self, repo_path: Path) -> list[str]:
        raise NotImplementedError(
            "ZodAdapter is an architectural extension stub; Track 1 targets pallets/click."
        )

    def run_baseline_tests(
        self,
        repo_path: Path,
        targets: list[str] | None = None,
    ) -> tuple[bool, int, float, str]:
        raise NotImplementedError(
            "ZodAdapter execution is not enabled in Track 1; use ClickPythonAdapter."
        )

    def docker_template_params(self) -> dict[str, Any]:
        return {
            "repo_name": self.repo_name,
            "repo_url": self.repo_url,
            "base_commit": self.base_commit,
            "release_tag": self.release_tag,
            "license_id": self.license_id,
            "base_image": "node:22-slim",
        }
