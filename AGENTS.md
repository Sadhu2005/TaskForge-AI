# TaskForge-AI — Agent Instructions

> Entry point for all AI agents working on TaskForge-AI. Read this file and all linked governance documents before writing code.

## Project Overview

TaskForge-AI is an automated **Coding Task Factory** CLI pipeline for the Innodata AI Hackathon (Track 1). It ingests a compulsory open-source repository (`pallets/click` primary, with a pluggable `RepoAdapter` architecture extensible to `colinhacks/zod` and `open-source-parsers/jsoncpp`) at a verified release `base_commit`, synthesizes **5 substantively different feature-development task packages** using isolated `git worktree` execution, and validates every package through **5 adversarial gates** including Harbor `0.25.0` (`nop → 0.0`, `oracle → 1.0`) and diff-scoped AST mutation testing.

## Mandatory Rules (Read Before Coding)

| Rule | File | Summary |
|------|------|---------|
| All project rules | `agents/governance/RULES.md` | Branching, TDD, 600-line limit, YAGNI, LF compliance |
| Branching workflow | `agents/governance/BRANCHING_RULE.md` | `<type>/<scope>-<description>`, no direct commits to `main` |
| Agent switching | `agents/governance/AGENT_SWITCHING.md` | Onboarding protocol for new agents |
| Governance model | `agents/governance/AGENT_GOVERNANCE.md` | Uniform rules for all agents |
| Workboard CLI | `scripts/governance/workboard.mjs` | Claim, resolve, transition, check, render |
| Governance validator | `scripts/governance/validate-agent-governance.mjs` | Schema, claims, 600-line, branch, LF, conditional API checks |
| Cursor hooks | `.cursor/hooks/agent-workboard.mjs` | Lifecycle hooks (`sessionStart`, `afterFileEdit`, `stop`, etc.) |
| Execution rule | `.cursor/rules/taskforge-execution-governance.mdc` | `alwaysApply`: claim-before-edit, TDD, evidence, LF |

## Key Rules Summary

1. **Claim before edit:** Claim a work item via `npm run agents:claim -- <item-id> <agent-name>` before editing.
2. **Feature branching:** `<type>/<scope>-<description>`. No direct commits to `main`.
3. **RED → GREEN → REFACTOR TDD:** Write failing tests first; all tests in `testing/` and `tests/governance/` must pass before advancing.
4. **File size limit:** Every code file must stay under 600 lines.
5. **LF line endings:** Enforce LF (`\n`) on all shell scripts, patches, Dockerfiles, TOML, Python, and task files.
6. **Verification evidence:** Supply test or Harbor validation evidence when resolving work items.
7. **CLI-first YAGNI:** Keep the codebase focused on Track 1 deliverables (D1–D5); apply `/api/v0/` and `/api/v1/` versioning only if HTTP API modules exist.

## Project Structure

```
agents/           # Agent governance policies & skills index
backend/          # Python TaskForge Coding Task Factory pipeline (CLI, core, adapters, services)
documentation/    # Architecture, Harbor specs, user guides, technical explanation, model declarations
evidence/         # Archived Harbor nop/oracle logs, validation reports, mutation matrices
governance/       # work-items.json source of truth
scripts/          # Governance CLI & validation scripts
TEMPLATES/        # Verified Harbor 0.25.0 task package templates
tasks/            # Generated & validated Harbor 0.25.0 task packages (5 tasks)
testing/          # Python test pyramid (unit, backend-unit, integration, functional, regression, e2e, test-data)
tests/governance/ # Node.js unit tests for workboard, hooks, and validator
```

## Agent Skills & Methodologies

See `agents/skills/SKILLS_INDEX.md`. Active methodologies applied across all agents:
- **ponytail** (active user-level Cursor skill): YAGNI, minimal code, clean review
- **superpowers** methodology: RED→GREEN→REFACTOR TDD and structured verification
- **addyosmani** SDLC lifecycle: DEFINE → PLAN → BUILD → VERIFY → REVIEW → SHIP

## Standard Workflow

1. Create branch: `git checkout -b <type>/<scope>-<description>`
2. Claim item: `npm run agents:claim -- <item-id> <agent-name>`
3. Implement via RED → GREEN → REFACTOR TDD
4. Verify: `pytest testing/` + `npm run test:governance` + `npm run check:governance`
5. Resolve with evidence: `npm run agents:resolve -- <item-id> "<evidence>"`
6. Render dashboard (`npm run agents:render`), commit, push, and open PR against `main`
