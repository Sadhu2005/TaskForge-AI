"""Backend unit tests for backend.core.diversity_gate (5-axis, anti-bugfix, upstream collision)."""

from __future__ import annotations

from backend.core.diversity_gate import DiversityReport, evaluate_proposals
from backend.core.models import FeatureProposal, VariationAxis


def _make_five_orthogonal() -> list[FeatureProposal]:
    return [
        FeatureProposal(
            task_slug="duration-param-type",
            title="DurationParamType for Human Time Durations",
            axis=VariationAxis.AXIS_1_PARAM_TYPE,
            summary="Add DurationParamType parsing 30s/5m/2h into timedelta.",
            target_modules=["src/click/types.py", "src/click/__init__.py"],
            public_symbols=["DurationParamType"],
            rationale="Typed duration parsing.",
        ),
        FeatureProposal(
            task_slug="option-constraints-engine",
            title="Declarative Option Mutually Exclusive & Requires Rules",
            axis=VariationAxis.AXIS_2_OPTION_CONSTRAINTS,
            summary="Add opt-in conflicts_with and requires_options attributes on Option.",
            target_modules=["src/click/core.py"],
            public_symbols=["Option.conflicts_with", "Option.requires_options"],
            rationale="Declarative CLI option constraint validation.",
        ),
        FeatureProposal(
            task_slug="group-command-aliases",
            title="Group Command Aliases & Resolution Hook",
            axis=VariationAxis.AXIS_3_DISPATCH_LIFECYCLE,
            summary="Add opt-in aliases parameter on Group.command and alias dispatch.",
            target_modules=["src/click/core.py", "src/click/decorators.py"],
            public_symbols=["Group.resolve_alias"],
            rationale="Ergonomic subcommand aliases.",
        ),
        FeatureProposal(
            task_slug="command-json-schema-export",
            title="Structured JSON Introspection Export for Commands",
            axis=VariationAxis.AXIS_4_INTROSPECTION_FORMATTING,
            summary="Add Command.to_schema_dict() returning deterministic structured spec.",
            target_modules=["src/click/formatting.py", "src/click/core.py"],
            public_symbols=["Command.to_schema_dict"],
            rationale="Machine-readable CLI introspection.",
        ),
        FeatureProposal(
            task_slug="context-default-provenance",
            title="Context Parameter Source Provenance & Fuzzy Command Suggestions",
            axis=VariationAxis.AXIS_5_CONTEXT_ERROR_RECOVERY,
            summary="Add Context.parameter_provenance() and deterministic typo suggestions.",
            target_modules=["src/click/exceptions.py", "src/click/core.py"],
            public_symbols=["Context.parameter_provenance"],
            rationale="Auditable parameter origins and helpful error recovery.",
        ),
    ]


def test_diversity_gate_accepts_five_orthogonal_novel_proposals() -> None:
    report = evaluate_proposals(_make_five_orthogonal(), existing_symbols=["ParamType", "Option", "Group"])
    assert isinstance(report, DiversityReport)
    assert report.passed is True
    assert report.errors == []
    assert len(report.covered_axes) == 5


def test_diversity_gate_rejects_bugfix_and_upstream_symbol_collision() -> None:
    proposals = _make_five_orthogonal()
    proposals[0] = FeatureProposal(
        task_slug="fix-int-range-crash",
        title="Fix bug in IntRange regression crash",
        axis=VariationAxis.AXIS_1_PARAM_TYPE,
        summary="Fix regression bug when IntRange gets None.",
        target_modules=["src/click/types.py"],
        public_symbols=["ParamType"],  # collides with existing upstream symbol!
        rationale="Bug fix",
    )
    report = evaluate_proposals(proposals, existing_symbols=["ParamType", "IntRange"])
    assert report.passed is False
    assert any("bug-fix" in e.lower() for e in report.errors)
    assert any("ParamType" in e for e in report.errors)


def test_diversity_gate_rejects_duplicate_axis_and_symbol_overlap() -> None:
    proposals = _make_five_orthogonal()
    proposals[1] = proposals[0].model_copy(update={"task_slug": "second-duration-type"})
    report = evaluate_proposals(proposals, existing_symbols=[])
    assert report.passed is False
    assert any("axis" in e.lower() for e in report.errors)
    assert any("overlap" in e.lower() or "duplicate" in e.lower() for e in report.errors)
