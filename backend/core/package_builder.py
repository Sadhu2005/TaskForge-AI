"""Stage 6 Harbor 0.25.0 Task Package Builder with strict LF enforcement and schema validation."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from harbor.models.task.task import Task

from backend.core.fs_utils import assert_no_crlf, write_json_atomic, write_lf_text
from backend.core.models import RepoContext, SynthesisResult, TaskSpec, TestSuiteResult


def _render_template(template_path: Path, replacements: dict[str, str]) -> str:
    content = template_path.read_text(encoding="utf-8")
    for placeholder, value in replacements.items():
        content = content.replace(placeholder, value)
    return content


def _toml_escape(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").strip()


def build_task_package(
    *,
    spec: TaskSpec,
    synthesis: SynthesisResult,
    test_suite: TestSuiteResult,
    repo_ctx: RepoContext,
    templates_dir: Path | str,
    output_root: Path | str,
    validate_harbor_model: bool = True,
) -> Path:
    """Assemble a complete, LF-clean Harbor 0.25.0 task folder and validate TaskConfig."""
    tpl_dir = Path(templates_dir)
    task_dir = Path(output_root) / spec.task_slug
    if task_dir.exists():
        shutil.rmtree(task_dir)

    (task_dir / "environment").mkdir(parents=True, exist_ok=True)
    (task_dir / "solution").mkdir(parents=True, exist_ok=True)
    (task_dir / "tests").mkdir(parents=True, exist_ok=True)

    replacements = {
        "{{task_slug}}": spec.task_slug,
        "{{task_slug_underscore}}": spec.task_slug.replace("-", "_"),
        "{{feature_title}}": _toml_escape(spec.proposal.title),
        "{{feature_summary}}": _toml_escape(spec.proposal.summary),
        "{{keywords_json}}": json.dumps(spec.proposal.keywords),
        "{{repo_name}}": _toml_escape(repo_ctx.repo_name),
        "{{repo_url}}": _toml_escape(repo_ctx.repo_url),
        "{{base_commit}}": repo_ctx.base_commit,
        "{{release_tag}}": _toml_escape(repo_ctx.release_tag),
        "{{license_id}}": _toml_escape(repo_ctx.license_id),
        "{{variation_axis}}": spec.proposal.axis.value,
        "{{difficulty}}": _toml_escape(spec.proposal.difficulty),
    }

    # 1. instruction.md & task.toml
    write_lf_text(task_dir / "instruction.md", spec.instruction_md)
    task_toml = _render_template(tpl_dir / "task.toml.template", replacements)
    write_lf_text(task_dir / "task.toml", task_toml)

    # 2. environment/Dockerfile (never installs harbor inside container)
    dockerfile = _render_template(tpl_dir / "Dockerfile.template", replacements)
    write_lf_text(task_dir / "environment" / "Dockerfile", dockerfile)

    # 3. solution/solve.sh & solution/patch.diff
    solve_sh = _render_template(tpl_dir / "solve.sh.template", replacements)
    write_lf_text(task_dir / "solution" / "solve.sh", solve_sh, executable=True)
    write_lf_text(task_dir / "solution" / "patch.diff", synthesis.patch_diff)

    # 4. tests/test.sh, grade.py, test_<slug>.py, fail_to_pass.json, pass_to_pass.json
    test_sh = _render_template(tpl_dir / "test.sh.template", replacements)
    write_lf_text(task_dir / "tests" / "test.sh", test_sh, executable=True)
    grade_py = _render_template(tpl_dir / "grade.py.template", replacements)
    write_lf_text(task_dir / "tests" / "grade.py", grade_py)
    write_lf_text(task_dir / "tests" / test_suite.test_filename, test_suite.test_code)
    write_json_atomic(task_dir / "tests" / "fail_to_pass.json", test_suite.fail_to_pass_nodes)
    write_json_atomic(task_dir / "tests" / "pass_to_pass.json", repo_ctx.pass_to_pass_tests)

    # Gate 1 static checks: strict LF + official Harbor 0.25.0 TaskConfig schema load
    assert_no_crlf(task_dir)
    if validate_harbor_model:
        Task(task_dir)
    return task_dir
