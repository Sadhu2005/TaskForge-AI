"""Production RepoAdapter implementation for pallets/click (Python 3.12 + pytest)."""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from backend.core.adapters.base import RepoAdapter
from backend.core.config import (
    CLICK_BASE_COMMIT,
    CLICK_LICENSE,
    CLICK_RELEASE_TAG,
    CLICK_REPO_NAME,
    CLICK_REPO_URL,
)

PASSED_COUNT_RE = re.compile(r"(\d+)\s+passed")

# Deterministic, fast, high-signal Click regression modules (all pure offline)
CURATED_CLICK_PASS_TO_PASS = [
    "tests/test_arguments.py",
    "tests/test_basic.py",
    "tests/test_chain.py",
    "tests/test_command_decorators.py",
    "tests/test_commands.py",
    "tests/test_context.py",
    "tests/test_defaults.py",
    "tests/test_formatting.py",
    "tests/test_info_dict.py",
    "tests/test_options.py",
    "tests/test_parser.py",
    "tests/test_testing.py",
]


class ClickPythonAdapter(RepoAdapter):
    """Adapter targeting pallets/click at locked release 8.5.1."""

    def __init__(
        self,
        *,
        repo_url: str = CLICK_REPO_URL,
        base_commit: str = CLICK_BASE_COMMIT,
        release_tag: str = CLICK_RELEASE_TAG,
        license_id: str = CLICK_LICENSE,
        python_executable: str | None = None,
    ) -> None:
        self.repo_name = CLICK_REPO_NAME
        self.repo_url = repo_url
        self.release_tag = release_tag
        self.base_commit = base_commit
        self.license_id = license_id
        self.source_subdir = "src/click"
        self.python_executable = python_executable or sys.executable

    def discover_pass_to_pass_tests(self, repo_path: Path) -> list[str]:
        """Return curated Click regression files when present, else all tests/test_*.py files."""
        present_curated = [rel for rel in CURATED_CLICK_PASS_TO_PASS if (repo_path / rel).exists()]
        if present_curated:
            return present_curated
        tests_dir = repo_path / "tests"
        if not tests_dir.exists():
            return []
        return sorted(
            f"tests/{p.name}"
            for p in tests_dir.glob("test_*.py")
            if p.is_file()
        )

    def run_baseline_tests(
        self,
        repo_path: Path,
        targets: list[str] | None = None,
    ) -> tuple[bool, int, float, str]:
        """Execute pytest against ``repo_path`` with ``src/`` prepended to PYTHONPATH."""
        test_args = targets if targets else self.discover_pass_to_pass_tests(repo_path)
        cmd = [self.python_executable, "-m", "pytest", "-q", *test_args]
        env = dict(os.environ)
        src_dir = str((repo_path / "src").resolve())
        existing_pp = env.get("PYTHONPATH", "")
        env["PYTHONPATH"] = f"{src_dir}{os.pathsep}{existing_pp}" if existing_pp else src_dir

        started = time.monotonic()
        proc = subprocess.run(
            cmd,
            cwd=str(repo_path),
            env=env,
            capture_output=True,
            text=True,
            check=False,
        )
        duration = round(time.monotonic() - started, 3)
        output = (proc.stdout + "\n" + proc.stderr).strip()
        match = PASSED_COUNT_RE.search(output)
        passed_count = int(match.group(1)) if match else 0
        return proc.returncode == 0, passed_count, duration, output

    def docker_template_params(self) -> dict[str, Any]:
        return {
            "repo_name": self.repo_name,
            "repo_url": self.repo_url,
            "base_commit": self.base_commit,
            "release_tag": self.release_tag,
            "license_id": self.license_id,
            "base_image": "python:3.12-slim",
            "pytest_version": "8.4.1",
        }
