# TaskForge-AI — Claude Code Instructions

## Project Rules

All rules in `AGENTS.md`, `agents/governance/RULES.md`, and `.cursor/rules/taskforge-execution-governance.mdc` apply:

1. **Feature branching:** Create `<type>/<scope>-<description>` branch before any work. No direct commits to `main`.
2. **Claim before edit:** Claim the matching work item via `npm run agents:claim -- <item-id> <agent-name>`.
3. **RED → GREEN → REFACTOR TDD:** Write failing tests first; all Python (`testing/`) and governance (`tests/governance/`) tests must pass.
4. **File size limit & LF:** Every code file under 600 lines; LF line endings on all scripts, diffs, Dockerfiles, and task artifacts.
5. **CLI-first YAGNI:** Focus on the Python Coding Task Factory pipeline and Harbor `0.25.0` task packages.

## Project Structure

- `backend/` — Python Coding Task Factory pipeline (`cli.py`, `core/`, `core/adapters/`, `services/`)
- `TEMPLATES/` — Verified Harbor `0.25.0` task package templates
- `tasks/` — Generated and validated Harbor `0.25.0` task packages
- `evidence/` — Validation logs, metrics, and mutation testing reports
- `testing/` — Python test pyramid (`unit`, `backend-unit`, `integration`, `functional`, `regression`, `e2e`, `test-data`)
- `tests/governance/` — Node.js unit tests for governance scripts and hooks
- `documentation/` — Architecture, Harbor validation guide, setup guide, technical explanation, model declarations
- `agents/` — Agent governance rules & skills index

## Commands

- Governance check: `npm run check:governance`
- Governance tests: `npm run test:governance`
- Python tests: `.venv/Scripts/python -m pytest testing/ -v`
- Render dashboard: `npm run agents:render`
