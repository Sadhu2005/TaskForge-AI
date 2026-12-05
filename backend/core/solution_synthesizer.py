"""Stage 4 Reference Solution Synthesizer with isolated git worktree & bounded self-healing loop."""

from __future__ import annotations

import ast
import json
import py_compile
import re
from pathlib import Path
from typing import Any

from backend.core.adapters.base import RepoAdapter
from backend.core.fs_utils import normalize_lf, write_lf_text
from backend.core.models import RepoContext, SynthesisResult, TaskSpec
from backend.core.worktree_manager import WorktreeManager
from backend.services.llm_client import LLMClient

IDENT_RE = re.compile(r"\b[A-Za-z_][A-Za-z0-9_]*\b")
QUALIFIED_REF_RE = re.compile(r"\b([A-Za-z_][A-Za-z0-9_]*)\.([A-Za-z_][A-Za-z0-9_]*)\b")
DEFAULT_EXCERPT_MAX_CHARS = 36000

SYNTH_SYSTEM_PROMPT = """You implement reference solutions inside pallets/click strictly matching the given specification.
Rules:
1. Edit ONLY production source files under src/click/. NEVER create or edit test files.
2. Changes must be strictly additive with zero regressions to existing Click behavior.
3. Return ONLY valid JSON with key "edits": a list of edit objects. Each edit object supports EITHER:
   - {"file_path": "src/click/...", "search": "<exact verbatim snippet>", "replace": "<replacement snippet>"}
   - {"file_path": "src/click/...", "content": "<full file contents>"}
4. For existing files (especially large modules shown as AST-targeted excerpts), PREFER targeted search/replace edits copying exact verbatim lines from file_excerpts. Use content only for new or small complete files.
5. Ensure valid Python 3.12 syntax and exports in src/click/__init__.py where specified."""


def _merge_spans(spans: list[tuple[int, int]], total_lines: int) -> list[tuple[int, int]]:
    clamped = sorted(
        (max(1, s), min(total_lines, e))
        for s, e in spans
        if s <= e and e >= 1 and s <= total_lines
    )
    if not clamped:
        return []
    merged: list[tuple[int, int]] = [clamped[0]]
    for start, end in clamped[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end + 3:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def _render_spans(lines: list[str], spans: list[tuple[int, int]]) -> str:
    if not spans:
        return ""
    chunks: list[str] = []
    prev_end = 0
    for start, end in spans:
        if prev_end > 0 and start > prev_end + 1:
            chunks.append(f"# ... (omitted lines {prev_end + 1}-{start - 1}) ...")
        chunks.append("\n".join(lines[start - 1 : end]))
        prev_end = end
    if prev_end < len(lines):
        chunks.append(f"# ... (omitted lines {prev_end + 1}-{len(lines)}) ...")
    return "\n".join(chunks)


def _node_start_line(node: ast.AST) -> int:
    decorators = getattr(node, "decorator_list", ())
    lines = [getattr(node, "lineno", 1), *(getattr(d, "lineno", 1) for d in decorators)]
    return min(lines)


def _collect_class_spans(
    cls_node: ast.ClassDef,
    referenced_names: set[str],
    qualified_methods: set[str],
    *,
    is_primary: bool,
) -> tuple[list[tuple[int, int]], list[tuple[int, int]]]:
    """Return ``(primary_spans, secondary_spans)`` for a matched class."""
    cls_start = _node_start_line(cls_node)
    cls_end = cls_node.end_lineno or cls_start
    if cls_end - cls_start <= 180:
        return ([(cls_start, cls_end)], []) if is_primary else ([], [(cls_start, cls_end)])

    methods = [
        child
        for child in cls_node.body
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef))
    ]
    header_end = min(methods[0].lineno - 1, cls_start + 35) if methods else min(cls_end, cls_start + 35)
    primary_spans: list[tuple[int, int]] = []
    secondary_spans: list[tuple[int, int]] = []
    (primary_spans if is_primary else secondary_spans).append((cls_start, max(cls_start, header_end)))

    explicit_matches = [
        m for m in methods if m.name in qualified_methods or m.name in referenced_names
    ]
    for method in methods:
        m_end = min(cls_end, (method.end_lineno or method.lineno) + 2)
        m_span = (_node_start_line(method), m_end)
        if method.name in qualified_methods:
            (primary_spans if is_primary else secondary_spans).append(m_span)
        elif method.name in referenced_names:
            if is_primary and (not qualified_methods or method.name != "__init__"):
                primary_spans.append(m_span)
            else:
                secondary_spans.append(m_span)
        elif method.name == "__init__":
            (primary_spans if (is_primary and not explicit_matches) else secondary_spans).append(m_span)

    if is_primary and methods and len(explicit_matches) < 2:
        last_m = methods[-1]
        last_start = _node_start_line(last_m)
        last_end = last_m.end_lineno or last_start
        primary_spans.append((max(last_start, last_end - 40), last_end))

    return primary_spans, secondary_spans


def extract_relevant_source_context(
    source: str,
    *,
    spec_text: str,
    public_symbols: list[str],
    max_chars: int = DEFAULT_EXCERPT_MAX_CHARS,
) -> str:
    """Return full source if small, else verbatim AST-targeted spans within ``max_chars``."""
    text = normalize_lf(source)
    if len(text) <= max_chars:
        return text

    lines = text.splitlines()
    total_lines = len(lines)
    try:
        tree = ast.parse(text)
    except SyntaxError:
        half = max(200, (max_chars - 64) // 2)
        return f"{text[:half]}\n# ... (omitted middle of file) ...\n{text[-half:]}"

    primary_names: set[str] = set()
    for sym in public_symbols:
        primary_names.add(sym)
        for part in sym.split("."):
            if part:
                primary_names.add(part)
    referenced_names = primary_names | set(IDENT_RE.findall(spec_text))

    qualified_by_class: dict[str, set[str]] = {}
    for cls_name, meth_name in QUALIFIED_REF_RE.findall(spec_text):
        qualified_by_class.setdefault(cls_name, set()).add(meth_name)
    for sym in public_symbols:
        if "." in sym:
            cls_name, meth_name = sym.split(".", 1)
            qualified_by_class.setdefault(cls_name, set()).add(meth_name)

    first_def_line = next(
        (
            _node_start_line(node)
            for node in tree.body
            if isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
        ),
        min(80, total_lines),
    )
    header_span = (1, min(max(first_def_line - 1, 1), 90))
    tail_span = (max(1, total_lines - 50), total_lines)

    must_have: list[tuple[int, int]] = [header_span, tail_span]
    secondary: list[tuple[int, int]] = []

    for node in tree.body:
        if not isinstance(node, (ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        if node.name not in referenced_names:
            continue
        is_primary = node.name in primary_names
        if isinstance(node, ast.ClassDef):
            p_spans, s_spans = _collect_class_spans(
                node,
                referenced_names,
                qualified_by_class.get(node.name, set()),
                is_primary=is_primary,
            )
            must_have.extend(p_spans)
            secondary.extend(s_spans)
        else:
            bucket = must_have if is_primary else secondary
            bucket.append((_node_start_line(node), node.end_lineno or node.lineno))

    combined = _merge_spans(must_have + secondary, total_lines)
    rendered = _render_spans(lines, combined)
    if len(rendered) <= max_chars:
        return rendered

    # Budget fit: keep must_have spans first, then add secondary spans that fit.
    selected = list(must_have)
    for span in secondary:
        candidate = _render_spans(lines, _merge_spans(selected + [span], total_lines))
        if len(candidate) <= max_chars:
            selected.append(span)

    rendered = _render_spans(lines, _merge_spans(selected, total_lines))
    if len(rendered) <= max_chars:
        return rendered

    # Last-resort deterministic trim of largest non-anchor spans while preserving header & tail.
    anchors = {header_span, tail_span}
    trimmable = [s for s in selected if s not in anchors]
    trimmable.sort(key=lambda sp: sp[1] - sp[0], reverse=True)
    kept = list(selected)
    for span in trimmable:
        kept.remove(span)
        rendered = _render_spans(lines, _merge_spans(kept, total_lines))
        if len(rendered) <= max_chars:
            return rendered

    half = max(200, (max_chars - 64) // 2)
    return f"{text[:half]}\n# ... (omitted middle of file) ...\n{text[-half:]}"


def _apply_structured_edits(worktree_path: Path, edits: list[dict[str, Any]]) -> list[str]:
    """Apply structured full-content or search/replace edits inside ``src/`` only."""
    modified: list[str] = []
    for edit in edits:
        rel = str(edit["file_path"]).replace("\\", "/").lstrip("/")
        if not rel.startswith("src/"):
            raise ValueError(f"Refusing non-source edit outside src/: {rel}")
        target = (worktree_path / rel).resolve()
        if not str(target).startswith(str(worktree_path.resolve())):
            raise ValueError(f"Path traversal blocked: {rel}")

        if "content" in edit and edit["content"] is not None:
            write_lf_text(target, str(edit["content"]))
        elif "search" in edit and "replace" in edit:
            if not target.exists():
                raise ValueError(f"Cannot search/replace missing file: {rel}")
            current = normalize_lf(target.read_text(encoding="utf-8"))
            search_str = normalize_lf(str(edit["search"]))
            if not search_str:
                raise ValueError(f"Search snippet cannot be empty for {rel}")
            if search_str not in current:
                raise ValueError(f"Search snippet not found in {rel}")
            updated = current.replace(search_str, normalize_lf(str(edit["replace"])), 1)
            write_lf_text(target, updated)
        else:
            raise ValueError(f"Edit for {rel} must specify 'content' or 'search'+'replace'")
        if rel not in modified:
            modified.append(rel)
    return modified


def _compile_modified_python(worktree_path: Path, rel_paths: list[str]) -> str | None:
    """Syntax-check every modified Python file before running pytest."""
    for rel in rel_paths:
        if rel.endswith(".py"):
            try:
                py_compile.compile(str(worktree_path / rel), doraise=True)
            except py_compile.PyCompileError as exc:
                return str(exc)
    return None


def _build_synth_prompt(
    spec: TaskSpec,
    worktree_path: Path,
    feedback: str | None = None,
) -> str:
    snippets: dict[str, str] = {}
    for rel in spec.proposal.target_modules:
        path = worktree_path / rel
        if path.exists():
            text = path.read_text(encoding="utf-8", errors="replace")
            snippets[rel] = extract_relevant_source_context(
                text,
                spec_text=spec.instruction_md,
                public_symbols=spec.proposal.public_symbols,
            )
    payload: dict[str, Any] = {
        "task_slug": spec.task_slug,
        "instruction_md": spec.instruction_md,
        "target_modules": spec.proposal.target_modules,
        "public_symbols": spec.proposal.public_symbols,
        "file_excerpts": snippets,
    }
    if feedback:
        payload["previous_attempt_error"] = feedback[-3000:]
    return json.dumps(payload, indent=2)


def synthesize_solution(
    *,
    spec: TaskSpec,
    repo_ctx: RepoContext,
    adapter: RepoAdapter,
    worktree_mgr: WorktreeManager,
    llm_client: LLMClient,
    max_repair_attempts: int = 3,
) -> SynthesisResult:
    """Synthesize and verify a clean git diff in an isolated worktree with bounded self-repair."""
    feedback: str | None = None
    notes: list[str] = []

    for attempt in range(max_repair_attempts + 1):
        with worktree_mgr.checkout(repo_ctx.base_commit, name=f"synth-{spec.task_slug}-{attempt}") as wt:
            stage_name = f"synthesize:{spec.task_slug}:attempt{attempt}"
            prompt = _build_synth_prompt(spec, wt, feedback=feedback)
            try:
                response = llm_client.complete_json(stage_name, SYNTH_SYSTEM_PROMPT, prompt)
                edits = response.get("edits", []) if isinstance(response, dict) else []
                if not edits:
                    raise ValueError("LLM returned empty 'edits' list")
                modified_files = _apply_structured_edits(wt, edits)
            except Exception as exc:  # noqa: BLE001
                feedback = f"Edit application error: {exc}"
                notes.append(f"Attempt {attempt}: {feedback}")
                continue

            compile_err = _compile_modified_python(wt, modified_files)
            if compile_err:
                feedback = f"Python syntax error: {compile_err}"
                notes.append(f"Attempt {attempt}: {feedback}")
                continue

            ok, _, _, output = adapter.run_baseline_tests(wt, repo_ctx.pass_to_pass_tests or None)
            if not ok:
                feedback = f"Baseline regression test failure:\n{output[-2500:]}"
                notes.append(f"Attempt {attempt}: baseline pytest failed")
                continue

            patch_diff = worktree_mgr.extract_diff(wt, allowed_prefixes=("src/",))
            if not patch_diff.strip():
                feedback = "Extracted git diff was empty after applying edits."
                notes.append(f"Attempt {attempt}: empty diff")
                continue

        if worktree_mgr.verify_patch_applies(repo_ctx.base_commit, patch_diff):
            return SynthesisResult(
                task_slug=spec.task_slug,
                patch_diff=patch_diff,
                modified_files=sorted(modified_files),
                repair_attempts=attempt,
                local_pytest_passed=True,
                notes=notes,
            )
        feedback = "git apply --check failed on pristine base_commit."
        notes.append(f"Attempt {attempt}: {feedback}")

    raise RuntimeError(
        f"Failed to synthesize valid solution for '{spec.task_slug}' after {max_repair_attempts + 1} attempts. "
        f"Last error: {feedback}"
    )
