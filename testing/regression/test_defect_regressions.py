"""Regression tests guarding against previously identified defects in Track 1 TaskForge-AI."""

from __future__ import annotations

import importlib.machinery
import importlib.util
import tomllib
from pathlib import Path

import pytest
import yaml

from backend.core.fs_utils import assert_no_crlf, write_lf_text
from backend.core.harbor_validator import extract_reward_from_job_dir, validate_static_gate
from backend.core.models import MutantOutcome, MutationReport


def _load_grade_module():
    path = str(Path("TEMPLATES/grade.py.template").resolve())
    loader = importlib.machinery.SourceFileLoader("taskforge_grade_tpl", path)
    spec = importlib.util.spec_from_loader(loader.name, loader)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_regression_crlf_in_shell_script_is_caught(tmp_path: Path) -> None:
    script = tmp_path / "solve.sh"
    script.write_bytes(b"#!/usr/bin/env bash\r\ngit apply /solution/patch.diff\r\n")
    with pytest.raises(ValueError, match="CRLF"):
        assert_no_crlf(tmp_path)


def test_regression_harbor_installed_inside_dockerfile_is_rejected(tmp_path: Path) -> None:
    (tmp_path / "environment").mkdir()
    (tmp_path / "solution").mkdir()
    (tmp_path / "tests").mkdir()
    write_lf_text(tmp_path / "instruction.md", "# Feature\n")
    write_lf_text(tmp_path / "task.toml", 'schema_version = "1.4"\n[verifier]\nenvironment_mode = "shared"\n')
    write_lf_text(tmp_path / "environment" / "Dockerfile", "FROM python:3.12-slim\nRUN pip install harbor==0.25.0\n")
    write_lf_text(tmp_path / "solution" / "solve.sh", "#!/usr/bin/env bash\n")
    write_lf_text(tmp_path / "solution" / "patch.diff", "")
    write_lf_text(tmp_path / "tests" / "test.sh", "#!/usr/bin/env bash\n")
    write_lf_text(tmp_path / "tests" / "grade.py", "print(1)\n")
    write_lf_text(tmp_path / "tests" / "fail_to_pass.json", "[]\n")
    write_lf_text(tmp_path / "tests" / "pass_to_pass.json", "[]\n")

    _, _, errors = validate_static_gate(tmp_path)
    assert any("must NOT install harbor" in e for e in errors)


def test_regression_invalid_top_level_task_toml_keys_rejected_by_harbor_025(tmp_path: Path) -> None:
    (tmp_path / "environment").mkdir()
    (tmp_path / "solution").mkdir()
    (tmp_path / "tests").mkdir()
    write_lf_text(tmp_path / "instruction.md", "# Feature\n")
    # Legacy invalid top-level [repository] table that broke Harbor 0.25.0
    write_lf_text(tmp_path / "task.toml", 'schema_version = "1.4"\n[repository]\nname = "pallets/click"\n')
    write_lf_text(tmp_path / "environment" / "Dockerfile", "FROM python:3.12-slim\n")
    write_lf_text(tmp_path / "solution" / "solve.sh", "#!/usr/bin/env bash\n")
    write_lf_text(tmp_path / "solution" / "patch.diff", "")
    write_lf_text(tmp_path / "tests" / "test.sh", "#!/usr/bin/env bash\n")
    write_lf_text(tmp_path / "tests" / "grade.py", "print(1)\n")
    write_lf_text(tmp_path / "tests" / "fail_to_pass.json", "[]\n")
    write_lf_text(tmp_path / "tests" / "pass_to_pass.json", "[]\n")

    schema_ok, _, errors = validate_static_gate(tmp_path)
    assert schema_ok is False
    assert any("TaskConfig" in e for e in errors)


def test_regression_grade_py_forces_zero_reward_when_any_pass_to_pass_fails() -> None:
    grade = _load_grade_module()
    # Even if 100% of fail_to_pass passed, a single regression MUST yield 0.0
    reward_regressed = grade.compute_reward(
        p2p_ok=False,
        f2p_stats={"tests": 5, "passed": 5, "failures": 0, "errors": 0},
        f2p_exit=0,
        f2p_requested=5,
    )
    assert reward_regressed == 0.0

    reward_partial = grade.compute_reward(
        p2p_ok=True,
        f2p_stats={"tests": 4, "passed": 2, "failures": 2, "errors": 0},
        f2p_exit=1,
        f2p_requested=4,
    )
    assert reward_partial == pytest.approx(0.5)

    reward_full = grade.compute_reward(
        p2p_ok=True,
        f2p_stats={"tests": 4, "passed": 4, "failures": 0, "errors": 0},
        f2p_exit=0,
        f2p_requested=4,
    )
    assert reward_full == 1.0


def test_regression_mutation_kill_rate_and_fixture_result_parsing(tmp_path: Path) -> None:
    empty_report = MutationReport(task_slug="empty", mutants=[])
    assert empty_report.kill_rate == 0.0
    assert empty_report.passed(0.80) is False

    exact_threshold = MutationReport(
        task_slug="four-of-five",
        mutants=[
            MutantOutcome(mutant_id=f"m{i}", operator="op", file_path="a.py", line=i, killed=(i < 4))
            for i in range(5)
        ],
    )
    assert exact_threshold.kill_rate == pytest.approx(0.80)
    assert exact_threshold.passed(0.80) is True

    # Verify parsing of checked-in sample Harbor 0.25.0 result fixtures
    trial_dir = tmp_path / "run" / "trial_1"
    trial_dir.mkdir(parents=True)
    fixture = Path("testing/test-data/sample_harbor_oracle_result.json").read_text(encoding="utf-8")
    write_lf_text(trial_dir / "result.json", fixture)
    rewards, excs = extract_reward_from_job_dir(tmp_path)
    assert rewards == [1.0]
    assert excs == []


def test_regression_pyproject_pythonpath_and_ci_n_to_1_workflow() -> None:
    pyproject = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    pytest_opts = pyproject["tool"]["pytest"]["ini_options"]
    assert "." in pytest_opts.get("pythonpath", []), "pyproject.toml must declare pythonpath = ['.'] for CI pytest"

    ci = yaml.safe_load(Path(".github/workflows/ci.yml").read_text(encoding="utf-8"))
    jobs = ci["jobs"]
    expected_tiers = [
        "unit",
        "backend-unit",
        "integration",
        "functional",
        "regression",
        "e2e",
        "docker-e2e",
    ]
    for tier in expected_tiers:
        assert tier in jobs, f"Missing individual parallel CI job: {tier}"
        assert not jobs[tier].get("needs"), f"Tier job {tier} must run independently in parallel"

    assert "ci-gate" in jobs, "Missing final N:1 converging gate job 'ci-gate'"
    assert set(jobs["ci-gate"].get("needs", [])) == set(expected_tiers)

    setup_action = Path(".github/actions/setup-python-env/action.yml")
    assert setup_action.exists(), "Composite Python setup action must exist"
    action_text = setup_action.read_text(encoding="utf-8")
    assert "pip install -r requirements.txt" in action_text
    assert "pip install -e . --no-deps" in action_text

