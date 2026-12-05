"""Backend unit tests for RepoAdapter registry, ClickPythonAdapter, and extension stubs."""

from __future__ import annotations

from pathlib import Path

import pytest

from backend.core.adapters import get_adapter, list_adapters
from backend.core.adapters.base import RepoAdapter
from backend.core.adapters.click_adapter import ClickPythonAdapter
from backend.core.adapters.jsoncpp_adapter import JsonCppAdapter
from backend.core.adapters.zod_adapter import ZodAdapter


def test_adapter_registry_lists_three_compulsory_repos() -> None:
    names = list_adapters()
    assert "pallets/click" in names
    assert "colinhacks/zod" in names
    assert "open-source-parsers/jsoncpp" in names

    adapter = get_adapter("pallets/click")
    assert isinstance(adapter, ClickPythonAdapter)
    assert isinstance(adapter, RepoAdapter)


def test_click_adapter_docker_params_and_test_discovery(tmp_path: Path) -> None:
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_basic.py").write_text("def test_ok(): assert True\n", encoding="utf-8")
    (tmp_path / "tests" / "test_options.py").write_text("def test_opt(): assert True\n", encoding="utf-8")
    (tmp_path / "tests" / "helper.py").write_text("X = 1\n", encoding="utf-8")

    adapter = ClickPythonAdapter()
    discovered = adapter.discover_pass_to_pass_tests(tmp_path)
    assert discovered == ["tests/test_basic.py", "tests/test_options.py"]

    params = adapter.docker_template_params()
    assert params["repo_name"] == "pallets/click"
    assert len(params["base_commit"]) == 40
    assert params["license_id"] == "BSD-3-Clause"


def test_extension_stubs_raise_not_implemented_on_execution() -> None:
    zod = ZodAdapter()
    jsoncpp = JsonCppAdapter()
    assert zod.repo_name == "colinhacks/zod"
    assert jsoncpp.repo_name == "open-source-parsers/jsoncpp"

    with pytest.raises(NotImplementedError):
        zod.run_baseline_tests(Path("."))
    with pytest.raises(NotImplementedError):
        jsoncpp.run_baseline_tests(Path("."))
