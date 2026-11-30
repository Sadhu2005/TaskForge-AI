# TaskForge-AI

Automated Coding Task Factory pipeline for the Innodata AI Hackathon (Track 1).

## Project Structure

```
TaskForge-AI/
├── .agent-skills/          # Integrated agent skills (ponytail, ui-ux-pro-max, superpowers, addyosmani)
├── agents/                 # Agent governance & configurations
│   └── governance/         # RULES.md, AGENT_GOVERNANCE.md, BRANCHING_RULE.md, AGENT_SWITCHING.md
├── backend/                # Python pipeline (TaskForge core)
│   ├── api/, core/, services/, tests/
├── frontend/               # UI/UX frontend
│   ├── src/, public/, tests/
├── documentation/          # All project documentation
│   ├── api/, architecture/, user-guides/, agent-governance/, harbor/
├── testing/                # Centralized test suite
│   ├── unit/, integration/, e2e/, functional/, regression/, backend-unit/, test-data/
├── TEMPLATES/              # Harbor task templates
├── tasks/                  # Harbor task packages
├── AGENTS.md               # Agent entry point & rules
├── CLAUDE.md               # Claude Code instructions
└── README.md               # This file
```

## Rules for All Agents

1. **Feature branching:** Every change on its own branch. No direct commits to `main`.
2. **Test-first:** All tests must pass before progressing.
3. **File size limit:** Every code file under 600 lines.
4. **Agent governance:** All agents follow the same rules.

See `agents/governance/RULES.md` for full details.

## Agent Skills

Four agent skills are integrated:
- **ponytail** — YAGNI mindset, minimal code review
- **ui-ux-pro-max-skill** — UI/UX design intelligence
- **superpowers** — TDD, subagent-driven development
- **addyosmani agent-skills** — DEFINE→PLAN→BUILD→VERIFY→REVIEW→SHIP lifecycle

## Setup

See `documentation/user-guides/` for setup instructions.
