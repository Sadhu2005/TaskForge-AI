"""Stage 2 Feature Ideation: AST-grounded 5-axis additive feature ideation + backup candidate."""

from __future__ import annotations

import json

from backend.core.diversity_gate import DiversityReport, evaluate_proposals
from backend.core.models import FeatureProposal, RepoContext, VariationAxis
from backend.services.llm_client import LLMClient

IDEATION_SYSTEM_PROMPT = """You are a principal software architect designing Track 1 Coding Task Factory tasks.
Propose 5 substantively different, strictly additive library-level features for pallets/click (plus 1 backup).
Rules:
1. Each of the 5 primary proposals MUST cover a distinct VariationAxis:
   - axis_1_param_type (new additive ParamType subclass in click.types)
   - axis_2_option_constraints (declarative opt-in Option/Parameter constraints)
   - axis_3_dispatch_lifecycle (opt-in Group/Command dispatch or lifecycle hooks)
   - axis_4_introspection_formatting (opt-in structured machine-readable introspection/formatting)
   - axis_5_context_error_recovery (opt-in Context defaults/provenance or error recovery)
2. Every proposal MUST be strictly additive (no bug fixes, no breaking changes to defaults, no security exploits).
3. Never collide with existing upstream symbols listed in the prompt.
4. Zero network calls, external binaries, or credentials.
5. Output ONLY valid JSON: {"proposals": [{task_slug, title, axis, summary, target_modules, public_symbols, rationale, difficulty, is_backup}]}."""


def build_ideation_prompt(repo_ctx: RepoContext) -> str:
    """Construct compact AST-grounded user prompt for feature ideation."""
    modules_preview = [
        {
            "module": s.module,
            "classes": s.classes[:12],
            "functions": s.functions[:12],
        }
        for s in repo_ctx.symbols[:20]
    ]
    return json.dumps(
        {
            "repository": repo_ctx.repo_name,
            "release_tag": repo_ctx.release_tag,
            "base_commit": repo_ctx.base_commit,
            "required_axes": [axis.value for axis in VariationAxis],
            "existing_symbols_sample": repo_ctx.existing_symbol_names[:150],
            "recent_commits_sample": repo_ctx.recent_commit_subjects[:25],
            "modules": modules_preview,
        },
        indent=2,
    )


def ideate_features(
    repo_ctx: RepoContext,
    llm_client: LLMClient,
    *,
    strict: bool = True,
) -> tuple[list[FeatureProposal], list[FeatureProposal], DiversityReport]:
    """Generate 5 orthogonal primary proposals + backup candidates and run diversity_gate."""
    raw = llm_client.complete_json(
        stage="ideate",
        system_prompt=IDEATION_SYSTEM_PROMPT,
        user_prompt=build_ideation_prompt(repo_ctx),
    )
    items = raw.get("proposals", raw) if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        raise ValueError("Ideation LLM response must contain a 'proposals' JSON array")

    parsed = [FeatureProposal.model_validate(item) for item in items]
    primary = [p for p in parsed if not p.is_backup][:5]
    backups = [p for p in parsed if p.is_backup]

    report = evaluate_proposals(primary, repo_ctx.existing_symbol_names)
    if strict and not report.passed:
        raise ValueError(f"Ideation failed diversity gate: {'; '.join(report.errors)}")
    return primary, backups, report
