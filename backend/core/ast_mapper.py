"""Python AST surface scanner for grounded ideation and upstream symbol collision checks."""

from __future__ import annotations

import ast
from pathlib import Path

from backend.core.models import SymbolSummary


def _extract_exports(tree: ast.Module) -> list[str]:
    exports: list[str] = []
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "__all__":
                    if isinstance(node.value, (ast.List, ast.Tuple)):
                        for elt in node.value.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                exports.append(elt.value)
        elif isinstance(node, ast.ImportFrom):
            for alias in node.names:
                name = alias.asname or alias.name
                if name and not name.startswith("_") and name != "*":
                    exports.append(name)
    return sorted(set(exports))


def scan_python_file(file_path: Path, package_root: Path, package_name: str) -> SymbolSummary:
    """Parse a single Python source file into a SymbolSummary."""
    source = file_path.read_text(encoding="utf-8", errors="replace")
    tree = ast.parse(source, filename=str(file_path))

    rel = file_path.relative_to(package_root)
    if rel.name == "__init__.py":
        parts = [package_name, *rel.parent.parts]
    else:
        parts = [package_name, *rel.with_suffix("").parts]
    module_name = ".".join(p for p in parts if p and p != ".")

    classes: list[str] = []
    functions: list[str] = []
    methods_by_class: dict[str, list[str]] = {}

    for node in tree.body:
        if isinstance(node, ast.ClassDef) and not node.name.startswith("_"):
            classes.append(node.name)
            methods = [
                child.name
                for child in node.body
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
                and not child.name.startswith("_")
            ]
            methods_by_class[node.name] = sorted(set(methods))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and not node.name.startswith("_"):
            functions.append(node.name)

    return SymbolSummary(
        module=module_name,
        file_path=str(file_path.as_posix()),
        classes=sorted(set(classes)),
        functions=sorted(set(functions)),
        exports=_extract_exports(tree),
        methods_by_class=methods_by_class,
    )


def scan_python_package(package_dir: Path | str) -> list[SymbolSummary]:
    """Recursively scan all ``.py`` files under ``package_dir``."""
    root = Path(package_dir)
    if not root.exists():
        return []
    package_name = root.name
    summaries: list[SymbolSummary] = []
    for py_file in sorted(root.rglob("*.py")):
        if "__pycache__" in py_file.parts:
            continue
        summaries.append(scan_python_file(py_file, root, package_name))
    return summaries


def collect_existing_symbols(summaries: list[SymbolSummary]) -> list[str]:
    """Flatten SymbolSummary entries into a sorted set of public symbol names."""
    names: set[str] = set()
    for item in summaries:
        names.update(item.classes)
        names.update(item.functions)
        names.update(item.exports)
        for cls_name, methods in item.methods_by_class.items():
            for meth in methods:
                names.add(f"{cls_name}.{meth}")
    return sorted(names)
