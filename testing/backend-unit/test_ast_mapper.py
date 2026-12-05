"""Backend unit tests for backend.core.ast_mapper Python AST surface scanner."""

from __future__ import annotations

from pathlib import Path

from backend.core.ast_mapper import collect_existing_symbols, scan_python_package


def test_scan_python_package_indexes_classes_methods_functions_and_exports(tmp_path: Path) -> None:
    pkg = tmp_path / "src" / "click"
    pkg.mkdir(parents=True)
    (pkg / "__init__.py").write_text(
        'from .types import ParamType as ParamType\n__all__ = ["ParamType", "echo"]\n',
        encoding="utf-8",
    )
    (pkg / "types.py").write_text(
        "class ParamType:\n"
        "    def convert(self, value, param, ctx):\n"
        "        return value\n"
        "    def _private(self):\n"
        "        return None\n"
        "\n"
        "def echo(msg):\n"
        "    return msg\n",
        encoding="utf-8",
    )

    summaries = scan_python_package(pkg)
    by_mod = {s.module: s for s in summaries}
    assert "click.types" in by_mod
    assert by_mod["click.types"].classes == ["ParamType"]
    assert by_mod["click.types"].methods_by_class["ParamType"] == ["convert"]
    assert by_mod["click.types"].functions == ["echo"]

    symbols = collect_existing_symbols(summaries)
    assert "ParamType" in symbols
    assert "echo" in symbols
    assert "ParamType.convert" in symbols
    assert "_private" not in symbols
