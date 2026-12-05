"""Integration tests: real git worktree diff + git apply --check + package_builder -> Harbor TaskConfig."""

from __future__ import annotations

import subprocess
from pathlib import Path

from harbor.models.task.task import Task

from backend.core.fs_utils import assert_no_crlf
from backend.core.harbor_validator import validate_static_gate
from backend.core.models import (
    FeatureProposal,
    RepoContext,
    SynthesisResult,
    TaskSpec,
    TestSuiteResult,
    VariationAxis,
)
from backend.core.package_builder import build_task_package
from backend.core.worktree_manager import WorktreeManager


def test_real_worktree_diff_to_valid_harbor_task_package(tmp_path: Path) -> None:
    repo = tmp_path / "click_stub"
    (repo / "src" / "click").mkdir(parents=True)
    (repo / "tests").mkdir()
    (repo / "src" / "click" / "__init__.py").write_text(
        "from .types import ParamType as ParamType\n",
        encoding="utf-8",
        newline="\n",
    )
    (repo / "src" / "click" / "types.py").write_text(
        "class ParamType:\n    def convert(self, v, p, c):\n        return v\n",
        encoding="utf-8",
        newline="\n",
    )
    (repo / "tests" / "test_basic.py").write_text("def test_ok(): assert True\n", encoding="utf-8", newline="\n")
    subprocess.run(["git", "init"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "config", "user.email", "it@taskforge.ai"], cwd=repo, check=True)
    subprocess.run(["git", "config", "user.name", "TF Integration"], cwd=repo, check=True)
    subprocess.run(["git", "add", "."], cwd=repo, check=True)
    subprocess.run(["git", "commit", "-m", "baseline"], cwd=repo, check=True, capture_output=True)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True).stdout.strip()

    mgr = WorktreeManager(repo, tmp_path / "worktrees")
    with mgr.checkout(sha, name="int-edit") as wt:
        (wt / "src" / "click" / "types.py").write_text(
            "class ParamType:\n    def convert(self, v, p, c):\n        return v\n\n"
            "class SlugParamType(ParamType):\n    def convert(self, v, p, c):\n        return str(v).lower().replace(' ', '-')\n",
            encoding="utf-8",
            newline="\n",
        )
        patch_diff = mgr.extract_diff(wt, allowed_prefixes=("src/",))

    assert mgr.verify_patch_applies(sha, patch_diff) is True

    proposal = FeatureProposal(
        task_slug="slug-param-type",
        title="SlugParamType",
        axis=VariationAxis.AXIS_1_PARAM_TYPE,
        summary="Normalize strings into kebab-case slugs",
        target_modules=["src/click/types.py"],
        public_symbols=["SlugParamType"],
        rationale="Additive slug type",
    )
    task_dir = build_task_package(
        spec=TaskSpec(task_slug="slug-param-type", proposal=proposal, instruction_md="# Feature: SlugParamType\n"),
        synthesis=SynthesisResult(task_slug="slug-param-type", patch_diff=patch_diff, modified_files=["src/click/types.py"]),
        test_suite=TestSuiteResult(
            task_slug="slug-param-type",
            test_filename="test_slug_param_type.py",
            test_code="from click.types import SlugParamType\ndef test_slug():\n    assert SlugParamType().convert('Hi There', None, None) == 'hi-there'\n",
            fail_to_pass_nodes=["tests/test_slug_param_type.py::test_slug"],
            baseline_red_verified=True,
            patched_green_verified=True,
        ),
        repo_ctx=RepoContext(
            repo_name="pallets/click",
            repo_url=str(repo),
            base_commit=sha,
            release_tag="8.5.1",
            license_id="BSD-3-Clause",
            local_path=str(repo),
            pass_to_pass_tests=["tests/test_basic.py"],
        ),
        templates_dir=Path("TEMPLATES"),
        output_root=tmp_path / "tasks",
    )

    assert_no_crlf(task_dir)
    schema_ok, lf_ok, errors = validate_static_gate(task_dir)
    assert schema_ok is True and lf_ok is True and errors == []
    loaded = Task(task_dir)
    assert loaded.config.metadata["base_commit"] == sha
    assert mgr.verify_patch_applies(sha, (task_dir / "solution" / "patch.diff").read_text(encoding="utf-8")) is True
