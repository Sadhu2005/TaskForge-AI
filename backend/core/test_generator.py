"""Stage 5 Adversarial Test Generator: AST safety check + RED baseline + GREEN patched verification."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

from backend.core.adapters.base import RepoAdapter
from backend.core.fs_utils import normalize_lf, write_lf_text
from backend.core.models import RepoContext, SynthesisResult, TaskSpec, TestSuiteResult
from backend.core.worktree_manager import WorktreeManager
from backend.services.llm_client import LLMClient

FORBIDDEN_IMPORTS = frozenset(
    {
        "requests",
        "httpx",
        "urllib",
        "urllib3",
        "aiohttp",
        "socket",
        "http",
        "ftplib",
        "smtplib",
        "ssl",
    }
)

FORBIDDEN_CREDENTIAL_RE = re.compile(
    r"\b(OPENAI_API_KEY|ANTHROPIC_API_KEY|GEMINI_API_KEY|OPENROUTER_API_KEY|AWS_SECRET_ACCESS_KEY|GITHUB_TOKEN)\b"
)

TESTGEN_SYSTEM_PROMPT = """You write thorough, adversarial pytest suites strictly from the given instruction.md specification.
Rules:
1. Cover happy paths, boundary conditions, invalid inputs/exceptions, edge cases, and Click CliRunner integration.
2. NEVER import network modules (requests, urllib, socket, http, httpx) or read API keys/credentials.
3. Every test function MUST assert behavior that FAILS on baseline Click (nop) and PASSES when the feature is implemented.
4. Keep tests fast, deterministic, and completely offline.
5. Return ONLY valid JSON: {"test_code": "<full pytest module source>"}."""


def check_test_code_safety(test_code: str) -> list[str]:
    """AST-validate generated test code for syntax validity and zero network/credential usage."""
    violations: list[str] = []
    try:
        tree = ast.parse(test_code)
    except SyntaxError as exc:
        return [f"Syntax error in generated test suite: {exc}"]

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                root_mod = alias.name.split(".")[0]
                if root_mod in FORBIDDEN_IMPORTS:
                    violations.append(f"Forbidden network import detected: '{alias.name}'")
        elif isinstance(node, ast.ImportFrom) and node.module:
            root_mod = node.module.split(".")[0]
            if root_mod in FORBIDDEN_IMPORTS:
                violations.append(f"Forbidden network import detected: '{node.module}'")

    for match in FORBIDDEN_CREDENTIAL_RE.finditer(test_code):
        violations.append(f"Forbidden credential reference detected: '{match.group(0)}'")

    return violations


def extract_test_node_ids(test_code: str, relative_test_path: str) -> list[str]:
    """Extract exact pytest node IDs (top-level ``test_*`` functions and ``Test*`` methods)."""
    tree = ast.parse(test_code)
    rel = relative_test_path.replace("\\", "/")
    nodes: list[str] = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_"):
            nodes.append(f"{rel}::{node.name}")
        elif isinstance(node, ast.ClassDef) and node.name.startswith("Test"):
            for child in node.body:
                if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) and child.name.startswith("test_"):
                    nodes.append(f"{rel}::{node.name}::{child.name}")
    return nodes


def generate_feature_tests(
    *,
    spec: TaskSpec,
    synthesis: SynthesisResult,
    repo_ctx: RepoContext,
    adapter: RepoAdapter,
    worktree_mgr: WorktreeManager,
    llm_client: LLMClient,
    max_repair_attempts: int = 2,
    hardening_feedback: str | None = None,
) -> TestSuiteResult:
    """Generate spec-driven fail_to_pass pytest suite and verify RED on base + GREEN on patch."""
    slug_underscore = spec.task_slug.replace("-", "_")
    test_filename = f"test_{slug_underscore}.py"
    rel_test_path = f"tests/{test_filename}"

    feedback = hardening_feedback
    for attempt in range(max_repair_attempts + 1):
        prompt = json.dumps(
            {
                "task_slug": spec.task_slug,
                "instruction_md": spec.instruction_md,
                "acceptance_criteria": spec.acceptance_criteria,
                "test_file_path": rel_test_path,
                "feedback": feedback or "",
            },
            indent=2,
        )
        stage_suffix = f":harden{attempt}" if hardening_feedback else f":attempt{attempt}"
        payload = llm_client.complete_json(
            stage=f"testgen:{spec.task_slug}{stage_suffix}",
            system_prompt=TESTGEN_SYSTEM_PROMPT,
            user_prompt=prompt,
        )
        test_code = normalize_lf(str(payload.get("test_code", "")))
        safety_errors = check_test_code_safety(test_code)
        if safety_errors:
            feedback = f"Safety check failed: {'; '.join(safety_errors)}"
            continue

        node_ids = extract_test_node_ids(test_code, rel_test_path)
        if not node_ids:
            feedback = "No pytest test_* functions found in generated test_code."
            continue

        # 1) RED check on pristine base_commit (every feature test suite must fail at baseline)
        with worktree_mgr.checkout(repo_ctx.base_commit, name=f"red-{spec.task_slug}-{attempt}") as wt:
            write_lf_text(wt / rel_test_path, test_code)
            base_ok, base_passed, _, base_out = adapter.run_baseline_tests(wt, node_ids)
            if base_ok or base_passed > 0:
                feedback = (
                    f"RED verification failed: {base_passed}/{len(node_ids)} tests passed on pristine base_commit. "
                    "Every test must depend on the new feature and fail at baseline.\n"
                    f"{base_out[-1500:]}"
                )
                continue

        # 2) GREEN check on patched worktree
        with worktree_mgr.checkout(repo_ctx.base_commit, name=f"green-{spec.task_slug}-{attempt}") as wt:
            worktree_mgr.apply_patch(wt, synthesis.patch_diff)
            write_lf_text(wt / rel_test_path, test_code)
            patch_ok, _, _, patch_out = adapter.run_baseline_tests(wt, node_ids)
            if not patch_ok:
                feedback = f"GREEN verification failed on patched worktree:\n{patch_out[-2000:]}"
                continue

        return TestSuiteResult(
            task_slug=spec.task_slug,
            test_filename=test_filename,
            test_code=test_code,
            fail_to_pass_nodes=node_ids,
            baseline_red_verified=True,
            patched_green_verified=True,
        )

    raise RuntimeError(
        f"Failed to generate verified RED->GREEN test suite for '{spec.task_slug}'. Last feedback: {feedback}"
    )
