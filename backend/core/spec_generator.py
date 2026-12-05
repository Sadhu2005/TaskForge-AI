"""Stage 3 Spec Generator: Spec-first instruction.md synthesis with anti-leakage static linter."""

from __future__ import annotations

import json
import re
from pathlib import Path

from backend.core.fs_utils import normalize_lf
from backend.core.models import FeatureProposal, RepoContext, TaskSpec
from backend.services.llm_client import LLMClient

REQUIRED_SECTIONS = (
    "## Context",
    "## Objective",
    "## Public API & Requirements",
    "## Constraints",
    "## Examples",
    "## Verification Guidance",
    "## Definition of Done",
)

LEAKAGE_PATTERNS = (
    re.compile(r"solution/patch\.diff", re.IGNORECASE),
    re.compile(r"solution/solve\.sh", re.IGNORECASE),
    re.compile(r"fail_to_pass\.json", re.IGNORECASE),
    re.compile(r"pass_to_pass\.json", re.IGNORECASE),
    re.compile(r"/tests/grade\.py", re.IGNORECASE),
)

FORBIDDEN_ENV_PATTERNS = (
    re.compile(r"https?://(?!github\.com/pallets/click)", re.IGNORECASE),
    re.compile(r"\b(API_KEY|SECRET_TOKEN|OPENAI_API_KEY|AWS_SECRET)\b"),
)

SPEC_SYSTEM_PROMPT = """You write crystal-clear, self-contained feature specifications (instruction.md) for a coding benchmark.
Rules:
1. Specify exact public class/function/parameter names, types, defaults, return values, and edge cases.
2. Never mention solution/, patch.diff, solve.sh, fail_to_pass.json, or hidden test paths.
3. Require strictly additive behavior with zero network calls or credentials.
4. Output ONLY valid JSON: {"context_summary": str, "objective": str, "acceptance_criteria": [str], "examples": [str]}."""


def lint_instruction_markdown(markdown: str) -> list[str]:
    """Static linter rejecting missing required sections, solution leakage, and external network/secret refs."""
    errors: list[str] = []
    for heading in REQUIRED_SECTIONS:
        if heading not in markdown:
            errors.append(f"Missing required section heading: {heading}")
    for pattern in LEAKAGE_PATTERNS:
        if pattern.search(markdown):
            errors.append(f"Solution/test leakage detected matching pattern: {pattern.pattern}")
    for pattern in FORBIDDEN_ENV_PATTERNS:
        if pattern.search(markdown):
            errors.append(f"Forbidden external network or credential reference detected: {pattern.pattern}")
    if len(markdown.strip()) < 200:
        errors.append("instruction.md is too short to be an unambiguous specification (<200 chars)")
    return errors


def render_instruction_markdown(
    proposal: FeatureProposal,
    repo_ctx: RepoContext,
    *,
    context_summary: str,
    objective: str,
    acceptance_criteria: list[str],
    examples: list[str],
    template_path: Path,
) -> str:
    """Render instruction.md from TEMPLATES/instruction.md.template with strict LF output."""
    template = template_path.read_text(encoding="utf-8")
    bullets = "\n".join(f"- {item.strip()}" for item in acceptance_criteria if item.strip())
    examples_block = "\n\n".join(
        ex if "```" in ex else f"```python\n{ex.strip()}\n```"
        for ex in examples
        if ex.strip()
    )
    replacements = {
        "{{feature_title}}": proposal.title,
        "{{repo_name}}": repo_ctx.repo_name,
        "{{base_commit}}": repo_ctx.base_commit,
        "{{release_tag}}": repo_ctx.release_tag,
        "{{variation_axis}}": proposal.axis.value,
        "{{context_summary}}": context_summary.strip(),
        "{{objective}}": objective.strip(),
        "{{requirements_bullets}}": bullets,
        "{{examples_block}}": examples_block,
    }
    rendered = template
    for placeholder, value in replacements.items():
        rendered = rendered.replace(placeholder, value)
    return normalize_lf(rendered)


def generate_task_spec(
    proposal: FeatureProposal,
    repo_ctx: RepoContext,
    llm_client: LLMClient,
    *,
    template_path: Path,
) -> TaskSpec:
    """Generate and lint an unambiguous TaskSpec before any reference code or tests are written."""
    user_prompt = json.dumps(
        {
            "repository": repo_ctx.repo_name,
            "base_commit": repo_ctx.base_commit,
            "proposal": proposal.model_dump(mode="json"),
        },
        indent=2,
    )
    payload = llm_client.complete_json(
        stage=f"spec:{proposal.task_slug}",
        system_prompt=SPEC_SYSTEM_PROMPT,
        user_prompt=user_prompt,
    )
    acceptance_criteria = list(payload.get("acceptance_criteria", []))
    examples = list(payload.get("examples", []))
    markdown = render_instruction_markdown(
        proposal,
        repo_ctx,
        context_summary=str(payload.get("context_summary", proposal.summary)),
        objective=str(payload.get("objective", proposal.summary)),
        acceptance_criteria=acceptance_criteria,
        examples=examples,
        template_path=template_path,
    )
    lint_errors = lint_instruction_markdown(markdown)
    if lint_errors:
        raise ValueError(f"Generated instruction.md for '{proposal.task_slug}' failed linter: {'; '.join(lint_errors)}")

    return TaskSpec(
        task_slug=proposal.task_slug,
        proposal=proposal,
        instruction_md=markdown,
        acceptance_criteria=acceptance_criteria,
        examples=examples,
    )
