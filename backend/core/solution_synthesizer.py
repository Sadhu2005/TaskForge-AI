"""Stage 4 Reference Solution Synthesizer with isolated git worktree & bounded self-healing loop."""

from __future__ import annotations

import json
import py_compile
from pathlib import Path
from typing import Any

from backend.core.adapters.base import RepoAdapter
from backend.core.fs_utils import write_lf_text
from backend.core.models import RepoContext, SynthesisResult, TaskSpec
from backend.core.worktree_manager import WorktreeManager
from backend.services.llm_client import LLMClient

SYNTH_SYSTEM_PROMPT = """You implement reference solutions inside pallets/click strictly matching the given specification.
Rules:
1. Edit ONLY production source files under src/click/. NEVER create or edit test files.
2. Changes must be strictly additive with zero regressions to existing Click behavior.
3. Return ONLY valid JSON with key "edits": a list of edit objects. Each edit object supports EITHER:
   - {"file_path": "src/click/...", "content": "<full file contents>"}
   - {"file_path": "src/click/...", "search": "<exact existing snippet>", "replace": "<replacement snippet>"}
4. Ensure valid Python 3.12 syntax and exports in src/click/__init__.py where specified."""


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
            current = target.read_text(encoding="utf-8")
            search_str = str(edit["search"])
            if search_str not in current:
                raise ValueError(f"Search snippet not found in {rel}")
            updated = current.replace(search_str, str(edit["replace"]), 1)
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
            snippets[rel] = text[:12000]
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
