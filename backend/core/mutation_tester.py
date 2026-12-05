"""Gate 5 Diff-Scoped Python AST Mutation Tester enforcing >= 80% mutation kill rate."""

from __future__ import annotations

import ast
import copy
import re
import time
from dataclasses import dataclass
from pathlib import Path

from backend.core.adapters.base import RepoAdapter
from backend.core.fs_utils import write_lf_text
from backend.core.models import MutantOutcome, MutationReport
from backend.core.worktree_manager import WorktreeManager

DIFF_FILE_RE = re.compile(r"^\+\+\+\s+b/(.+)$")
HUNK_RE = re.compile(r"^@@\s+-\d+(?:,\d+)?\s+\+(\d+)(?:,(\d+))?\s+@@")


@dataclass
class MutantCandidate:
    """Concrete AST-mutated source variant targeting a changed line in solution/patch.diff."""

    mutant_id: str
    operator: str
    file_path: str
    line: int
    description: str
    mutated_source: str


def parse_added_lines_from_diff(patch_diff: str) -> dict[str, set[int]]:
    """Map each modified Python file path to the 1-based line numbers added by ``patch_diff``."""
    added: dict[str, set[int]] = {}
    current_file: str | None = None
    new_line = 0

    for raw_line in patch_diff.splitlines():
        file_match = DIFF_FILE_RE.match(raw_line)
        if file_match:
            path = file_match.group(1).strip()
            current_file = path if path.endswith(".py") else None
            if current_file:
                added.setdefault(current_file, set())
            continue
        hunk_match = HUNK_RE.match(raw_line)
        if hunk_match:
            new_line = int(hunk_match.group(1))
            continue
        if current_file is None:
            continue
        if raw_line.startswith("+") and not raw_line.startswith("+++"):
            added[current_file].add(new_line)
            new_line += 1
        elif raw_line.startswith("-") and not raw_line.startswith("---"):
            continue
        else:
            new_line += 1
    return added


def _mutate_node(tree: ast.AST, target_idx: int, mutator) -> str | None:
    cloned = copy.deepcopy(tree)
    nodes = list(ast.walk(cloned))
    if target_idx >= len(nodes):
        return None
    if not mutator(nodes[target_idx]):
        return None
    ast.fix_missing_locations(cloned)
    try:
        return ast.unparse(cloned) + "\n"
    except Exception:  # noqa: BLE001
        return None


def _swap_compare_op(node: ast.AST) -> bool:
    if not isinstance(node, ast.Compare) or not node.ops:
        return False
    op_map = {
        ast.Lt: ast.LtE,
        ast.LtE: ast.Lt,
        ast.Gt: ast.GtE,
        ast.GtE: ast.Gt,
        ast.Eq: ast.NotEq,
        ast.NotEq: ast.Eq,
        ast.In: ast.NotIn,
        ast.NotIn: ast.In,
    }
    first_type = type(node.ops[0])
    replacement = op_map.get(first_type)
    if replacement is None:
        return False
    node.ops[0] = replacement()
    return True


def _invert_if_condition(node: ast.AST) -> bool:
    if not isinstance(node, ast.If):
        return False
    node.test = ast.UnaryOp(op=ast.Not(), operand=node.test)
    return True


def _remove_raise_in_body(node: ast.AST) -> bool:
    if not isinstance(node, (ast.If, ast.ExceptHandler, ast.FunctionDef)):
        return False
    for i, stmt in enumerate(node.body):
        if isinstance(stmt, ast.Raise):
            node.body[i] = ast.Pass()
            return True
    return False


def _alter_return_value(node: ast.AST) -> bool:
    if not isinstance(node, ast.Return) or node.value is None:
        return False
    if isinstance(node.value, ast.Constant) and node.value.value is None:
        return False
    node.value = ast.Constant(value=None)
    return True


def _bypass_guard_bool(node: ast.AST) -> bool:
    if isinstance(node, ast.BoolOp):
        node.op = ast.Or() if isinstance(node.op, ast.And) else ast.And()
        return True
    if isinstance(node, ast.Constant) and isinstance(node.value, bool):
        node.value = not node.value
        return True
    return False


def _shift_binop(node: ast.AST) -> bool:
    if not isinstance(node, ast.BinOp):
        return False
    swap = {
        ast.Add: ast.Sub,
        ast.Sub: ast.Add,
        ast.Mult: ast.FloorDiv,
        ast.Div: ast.Mult,
    }
    repl = swap.get(type(node.op))
    if repl is None:
        return False
    node.op = repl()
    return True


OPERATORS = (
    ("boundary_shift", _swap_compare_op, "Mutate comparison operator boundary"),
    ("remove_raise", _remove_raise_in_body, "Suppress validation exception raise"),
    ("invert_condition", _invert_if_condition, "Invert conditional branch guard"),
    ("alter_return", _alter_return_value, "Replace return value with None"),
    ("flip_boolean", _bypass_guard_bool, "Flip boolean operator/constant"),
    ("arithmetic_swap", _shift_binop, "Swap binary arithmetic operator"),
)


def generate_diff_scoped_mutants(
    file_path: str,
    source: str,
    changed_lines: set[int],
    *,
    max_mutants: int = 5,
) -> list[MutantCandidate]:
    """Generate up to ``max_mutants`` diverse AST mutants scoped to diff-added lines."""
    tree = ast.parse(source)
    nodes = list(ast.walk(tree))
    candidates: list[MutantCandidate] = []
    seen_sources: set[str] = {source}
    used_operator_line: set[tuple[str, int]] = set()

    # Pass 1: diversify across operators first; Pass 2: fill up to max_mutants
    for diversify in (True, False):
        used_ops: set[str] = set()
        for op_name, op_fn, desc in OPERATORS:
            if len(candidates) >= max_mutants:
                break
            if diversify and op_name in used_ops:
                continue
            for idx, node in enumerate(nodes):
                lineno = getattr(node, "lineno", None)
                if lineno is None or lineno not in changed_lines:
                    continue
                if (op_name, lineno) in used_operator_line:
                    continue
                mutated = _mutate_node(tree, idx, op_fn)
                if mutated and mutated not in seen_sources:
                    seen_sources.add(mutated)
                    used_operator_line.add((op_name, lineno))
                    used_ops.add(op_name)
                    candidates.append(
                        MutantCandidate(
                            mutant_id=f"m{len(candidates) + 1}-{op_name}",
                            operator=op_name,
                            file_path=file_path,
                            line=lineno,
                            description=f"{desc} at {file_path}:{lineno}",
                            mutated_source=mutated,
                        )
                    )
                    if diversify or len(candidates) >= max_mutants:
                        break
    return candidates[:max_mutants]


def run_mutation_testing(
    *,
    task_slug: str,
    base_commit: str,
    patch_diff: str,
    test_filename: str,
    test_code: str,
    fail_to_pass_nodes: list[str],
    adapter: RepoAdapter,
    worktree_mgr: WorktreeManager,
    max_mutants: int = 5,
) -> MutationReport:
    """Apply diff-scoped AST mutants to patched source and verify fail_to_pass kills them."""
    added_map = parse_added_lines_from_diff(patch_diff)
    outcomes: list[MutantOutcome] = []

    with worktree_mgr.checkout(base_commit, name=f"mut-{task_slug}") as wt:
        worktree_mgr.apply_patch(wt, patch_diff)
        write_lf_text(wt / "tests" / test_filename, test_code)

        all_mutants: list[MutantCandidate] = []
        for rel_path, lines in sorted(added_map.items()):
            target = wt / rel_path
            if not target.exists() or not lines:
                continue
            original = target.read_text(encoding="utf-8")
            remaining = max_mutants - len(all_mutants)
            if remaining <= 0:
                break
            all_mutants.extend(
                generate_diff_scoped_mutants(rel_path, original, lines, max_mutants=remaining)
            )

        for cand in all_mutants:
            target = wt / cand.file_path
            original = target.read_text(encoding="utf-8")
            started = time.monotonic()
            try:
                write_lf_text(target, cand.mutated_source)
                ok, _, _, _ = adapter.run_baseline_tests(wt, fail_to_pass_nodes)
                killed = not ok
            finally:
                write_lf_text(target, original)
            outcomes.append(
                MutantOutcome(
                    mutant_id=cand.mutant_id,
                    operator=cand.operator,
                    file_path=cand.file_path,
                    line=cand.line,
                    description=cand.description,
                    killed=killed,
                    duration_sec=round(time.monotonic() - started, 3),
                )
            )

    return MutationReport(task_slug=task_slug, mutants=outcomes)
