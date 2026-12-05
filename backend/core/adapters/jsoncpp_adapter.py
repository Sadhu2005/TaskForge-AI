"""Documented extension stub for open-source-parsers/jsoncpp (C++ / CMake / CTest)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from backend.core.adapters.base import RepoAdapter


class JsonCppAdapter(RepoAdapter):
    """Extension stub illustrating how TaskForge-AI generalizes to open-source-parsers/jsoncpp."""

    def __init__(self) -> None:
        self.repo_name = "open-source-parsers/jsoncpp"
        self.repo_url = "https://github.com/open-source-parsers/jsoncpp.git"
        self.release_tag = "1.9.6"
        self.base_commit = "0" * 40
        self.license_id = "MIT"
        self.source_subdir = "src/lib_json"

    def discover_pass_to_pass_tests(self, repo_path: Path) -> list[str]:
        raise NotImplementedError(
            "JsonCppAdapter is an architectural extension stub; Track 1 targets pallets/click."
        )

    def run_baseline_tests(
        self,
        repo_path: Path,
        targets: list[str] | None = None,
    ) -> tuple[bool, int, float, str]:
        raise NotImplementedError(
            "JsonCppAdapter execution is not enabled in Track 1; use ClickPythonAdapter."
        )

    def docker_template_params(self) -> dict[str, Any]:
        return {
            "repo_name": self.repo_name,
            "repo_url": self.repo_url,
            "base_commit": self.base_commit,
            "release_tag": self.release_tag,
            "license_id": self.license_id,
            "base_image": "gcc:14-bookworm",
        }
