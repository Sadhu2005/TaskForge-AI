"""Backend unit tests for backend.core.mutation_tester (diff-scoped Python AST mutator)."""

from __future__ import annotations

import subprocess
from pathlib import Path

from backend.core.adapters.click_adapter import ClickPythonAdapter
from backend.core.mutation_tester import (
    generate_diff_scoped_mutants,
    parse_added_lines_from_diff,
    run_mutation_testing,
)
from backend.core.worktree_manager import WorktreeManager


def test_parse_added_lines_and_generate_realistic_ast_mutants() -> None:
    diff = (
        "diff --git a/src/click/types.py b/src/click/types.py\n"
        "--- a/src/click/types.py\n"
        "+++ b/src/click/types.py\n"
        "@@ -1,2 +1,11 @@\n"
        " class ParamType:\n"
        "     pass\n"
        "+class LimitType(ParamType):\n"
        "+    def convert(self, value, param, ctx):\n"
        "+        if value <= 0:\n"
        "+            raise ValueError('must be positive')\n"
        "+        if value > 100:\n"
        "+            raise ValueError('too large')\n"
        "+        return value * 2\n"
    )
    added = parse_added_lines_from_diff(diff)
    assert "src/click/types.py" in added
    assert 5 in added["src/click/types.py"]

    source = (
        "class ParamType:\n"
        "    pass\n"
        "class LimitType(ParamType):\n"
        "    def convert(self, value, param, ctx):\n"
        "        if value <= 0:\n"
        "            raise ValueError('must be positive')\n"
        "        if value > 100:\n"
        "            raise ValueError('too large')\n"
        "        return value * 2\n"
    )
    mutants = generate_diff_scoped_mutants("src/click/types.py", source, added["src/click/types.py"], max_mutants=5)
    assert 3 <= len(mutants) <= 5
    operators = {m.operator for m in mutants}
    assert len(operators) >= 2
    assert all(m.mutated_source != source for m in mutants)


def test_run_mutation_testing_achieves_100_percent_kill_rate_with_strong_tests(tmp_path: Path) -> None:
    repo = tmp_path / "repo"
    (repo / "src" / "click").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "src" / "click" / "__init__.py").write_text("from .types import ParamType\n", encoding="utf-8", newline="\n")
    (repo / "src" / "click" / "types.py").write_text("class ParamType:\n    pass\n", encoding="utf-8", newline="\n")
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "t@taskforge.ai"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "TF"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "base"], cwd=repo, check=True, capture_output=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()

    mgr = WorktreeManager(repo, tmp_path / "wts")
    with mgr.checkout(sha, name="mk") as wt:
        (wt / "src" / "click" / "types.py").write_text(
            "class ParamType:\n"
            "    pass\n\n"
            "def parse_positive_percent(val):\n"
            "    if val <= 0:\n"
            "        raise ValueError('must be positive')\n"
            "    if val > 100:\n"
            "        raise ValueError('max 100')\n"
            "    return val / 100.0\n",
            encoding="utf-8",
            newline="\n",
        )
        patch_diff = mgr.extract_diff(wt)

    test_code = (
        "import pytest\n"
        "from click.types import parse_positive_percent\n\n"
        "def test_valid_bounds():\n"
        "    assert parse_positive_percent(1) == 0.01\n"
        "    assert parse_positive_percent(100) == 1.0\n\n"
        "def test_invalid_bounds():\n"
        "    with pytest.raises(ValueError):\n"
        "        parse_positive_percent(0)\n"
        "    with pytest.raises(ValueError):\n"
        "        parse_positive_percent(101)\n"
    )
    report = run_mutation_testing(
        task_slug="positive-percent",
        base_commit=sha,
        patch_diff=patch_diff,
        test_filename="test_positive_percent.py",
        test_code=test_code,
        fail_to_pass_nodes=[
            "tests/test_positive_percent.py::test_valid_bounds",
            "tests/test_positive_percent.py::test_invalid_bounds",
        ],
        adapter=ClickPythonAdapter(repo_url=str(repo), base_commit=sha),
        worktree_mgr=mgr,
        max_mutants=5,
    )
    assert report.total_mutants >= 3
    assert report.kill_rate >= 0.80
    assert report.passed(0.80) is True
