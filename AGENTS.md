# TaskForge-AI — Agent Instructions

> This file is the entry point for all AI agents working on this project. Read this file and all linked governance documents before writing any code.

## Project Overview

TaskForge-AI is an automated Coding Task Factory pipeline for the Innodata AI Hackathon (Track 1). It generates 5 substantively different feature-development task packages from a single repository, validated via Harbor 0.25.x (nop → 0.0, oracle → 1.0).

## Mandatory Rules (Read Before Coding)

| Rule | File | Summary |
|------|------|---------|
| All project rules | `agents/governance/RULES.md` | Branching, testing, file-size, agent governance |
| Branching workflow | `agents/governance/BRANCHING_RULE.md` | Feature branches only, no direct commits to `main` |
| Agent switching | `agents/governance/AGENT_SWITCHING.md` | Onboarding protocol for new agents |
| Governance model | `agents/governance/AGENT_GOVERNANCE.md` | Uniform rules for all agents |
| Workboard CLI | `scripts/governance/workboard.mjs` | Claim, resolve, transition work items |
| Cursor hooks | `.cursor/hooks/agent-workboard.mjs` | Lifecycle enforcement (sessionStart, afterFileEdit, etc.) |
| Execution rule | `.cursor/rules/taskforge-execution-governance.mdc` | alwaysApply: claim-before-edit, RED→GREEN TDD |

## Key Rules Summary

1. **Claim before edit:** Claim a work item via `workboard.mjs claim` before editing any file
2. **Feature branching:** Every change on its own branch (`feature/`, `fix/`, `refactor/`, etc.). No direct commits to `main`.
3. **Test-first, all-pass:** Unit, backend unit, integration, functional, regression, and E2E tests must all pass before progressing.
4. **RED→GREEN TDD:** Write failing test first, then minimal code to pass, then refactor.
5. **File size limit:** Every code file must be under 600 lines. Modularize when exceeded.
6. **Verification evidence:** Provide evidence when resolving work items.
7. **Agent governance:** All agents follow the same rules. No exceptions when switching agents.
8. **API versioning:** Use `/api/v0/` (experimental) and `/api/v1/` (stable) for all backend routes.

## Project Structure

```
.agent-skills/       # Integrated agent skills (read-only vendors)
agents/              # Agent governance & configurations
backend/             # Python pipeline (TaskForge core)
frontend/            # UI/UX frontend
documentation/       # All project documentation
testing/             # Centralized test suite (unit, integration, e2e, functional, regression, backend-unit, test-data)
TEMPLATES/           # Harbor task templates
tasks/               # Harbor task packages
```

## Agent Skills Integrated

| Skill | Source | Location |
|-------|--------|----------|
| ponytail | DietrichGebert/ponytail | `.agent-skills/ponytail/` |
| ui-ux-pro-max-skill | nextlevelbuilder/ui-ux-pro-max-skill | `.agent-skills/ui-ux-pro-max/` |
| superpowers | obra/superpowers | `.agent-skills/superpowers/` |
| agent-skills | addyosmani/agent-skills | `.agent-skills/addyosmani-agent-skills/` |

## Before Making Any Change

1. Create a feature branch: `git checkout -b <type>/<scope>-<description>`
2. Read `agents/governance/RULES.md` and `.cursor/rules/taskforge-execution-governance.mdc`
3. Claim a work item: `node scripts/governance/workboard.mjs claim <item-id> <agent-name>`
4. Implement with tests (RED→GREEN TDD)
5. Run all tests — they must pass
6. Verify no file exceeds 600 lines
7. Resolve with evidence: `node scripts/governance/workboard.mjs resolve <item-id> <evidence>`
8. Commit and push to your branch
9. Open PR against `main`
