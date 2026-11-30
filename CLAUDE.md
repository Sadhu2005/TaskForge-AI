# TaskForge-AI — Claude Code Instructions

## Project Rules

All rules in `agents/governance/RULES.md` apply. Specifically:

1. **Feature branching:** Create `feature/<name>` branch before any work. No direct commits to `main`.
2. **Test-first:** All test suites must pass before progressing to the next step.
3. **File size limit:** Every code file under 600 lines. Modularize when exceeded.
4. **Agent governance:** All agents follow the same rules.

## Project Structure

- `backend/` — Python pipeline
- `frontend/` — UI/UX frontend
- `testing/` — All test types (unit, integration, e2e, functional, regression, backend-unit)
- `documentation/` — All docs
- `.agent-skills/` — Integrated agent skills
- `agents/governance/` — Rule documents

## Available Agent Skills

- ponytail: `.agent-skills/ponytail/` (YAGNI, minimal code, code review)
- ui-ux-pro-max: `.agent-skills/ui-ux-pro-max/` (UI/UX design intelligence)
- superpowers: `.agent-skills/superpowers/` (TDD, subagent-driven development)
- addyosmani agent-skills: `.agent-skills/addyosmani-agent-skills/` (DEFINE→PLAN→BUILD→VERIFY→REVIEW→SHIP)

## Testing

Run all tests before committing. Test directories:
- `testing/unit/` — Unit tests
- `testing/backend-unit/` — Backend unit tests
- `testing/integration/` — Integration tests
- `testing/functional/` — Functional tests
- `testing/regression/` — Regression tests
- `testing/e2e/` — End-to-end tests

## Commands

- Create branch: `git checkout -b feature/<name>`
- Run tests: See `testing/README.md` for test runner instructions
