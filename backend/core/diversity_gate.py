"""Stage 2 Diversity & Novelty Gate enforcing R5 (5 orthogonal features) and R6 (no bug-fixes)."""

from __future__ import annotations

import re

from pydantic import BaseModel, Field

from backend.core.models import FeatureProposal, VariationAxis

BUGFIX_PATTERN = re.compile(
    r"\b(fix\s+bug|bug[\s-]?fix|regression\s+fix|hotfix|patch\s+crash|security\s+exploit|vulnerability)\b",
    re.IGNORECASE,
)


class DiversityReport(BaseModel):
    """Structured result from the pairwise diversity, axis, and upstream novelty gate."""

    passed: bool
    covered_axes: list[VariationAxis] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    pairwise_symbol_overlaps: dict[str, list[str]] = Field(default_factory=dict)


def _is_bugfix_like(proposal: FeatureProposal) -> bool:
    blob = f"{proposal.title} {proposal.summary} {proposal.rationale}"
    return bool(BUGFIX_PATTERN.search(blob))


def evaluate_proposals(
    proposals: list[FeatureProposal],
    existing_symbols: list[str],
    *,
    require_all_five_axes: bool = True,
) -> DiversityReport:
    """Validate 5-axis coverage, symbol disjointness, upstream novelty, and additive-only scope."""
    errors: list[str] = []
    overlaps: dict[str, list[str]] = {}
    existing_set = set(existing_symbols)

    axes = [p.axis for p in proposals]
    covered = sorted(set(axes), key=lambda a: a.value)

    if require_all_five_axes:
        if len(proposals) != 5:
            errors.append(f"Expected exactly 5 primary proposals, got {len(proposals)}")
        missing = [a.value for a in VariationAxis if a not in set(axes)]
        if missing:
            errors.append(f"Missing required variation axis coverage: {', '.join(missing)}")
        if len(set(axes)) != len(axes):
            errors.append("Duplicate variation axis detected among primary proposals")

    seen_slugs: set[str] = set()
    for prop in proposals:
        if prop.task_slug in seen_slugs:
            errors.append(f"Duplicate task_slug detected: {prop.task_slug}")
        seen_slugs.add(prop.task_slug)

        if _is_bugfix_like(prop):
            errors.append(
                f"Proposal '{prop.task_slug}' looks like a bug-fix or security task (prohibited by Track 1)"
            )

        for sym in prop.public_symbols:
            if sym in existing_set:
                errors.append(
                    f"Upstream symbol collision in '{prop.task_slug}': '{sym}' already exists at base_commit"
                )

    for i, first in enumerate(proposals):
        sym_a = set(first.public_symbols)
        for second in proposals[i + 1 :]:
            sym_b = set(second.public_symbols)
            shared = sorted(sym_a & sym_b)
            if shared:
                pair_key = f"{first.task_slug}::{second.task_slug}"
                overlaps[pair_key] = shared
                errors.append(
                    f"Public symbol overlap between '{first.task_slug}' and '{second.task_slug}': {', '.join(shared)}"
                )

    return DiversityReport(
        passed=len(errors) == 0,
        covered_axes=covered,
        errors=errors,
        pairwise_symbol_overlaps=overlaps,
    )
