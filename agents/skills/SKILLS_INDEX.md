# Local Agent Skills — TaskForge-AI

This directory contains project-specific agent skill overrides and custom skill configurations. The external vendor skills live in `.agent-skills/`; this directory holds local customizations.

## Purpose

- Override or extend vendor agent skills for project-specific needs
- Store custom skill definitions, prompts, and configurations
- Provide a single index of all skills available to agents in this project

## External Agent Skills (vendors — read-only)

| Skill | Source | Location | Purpose |
|-------|--------|----------|---------|
| ponytail | DietrichGebert/ponytail | `.agent-skills/ponytail/` | YAGNI mindset, minimal code, code review commands |
| ui-ux-pro-max-skill | nextlevelbuilder/ui-ux-pro-max-skill | `.agent-skills/ui-ux-pro-max/` | UI/UX design intelligence |
| superpowers | obra/superpowers | `.agent-skills/superpowers/` | TDD, subagent-driven development |
| addyosmani agent-skills | addyosmani/agent-skills | `.agent-skills/addyosmani-agent-skills/` | DEFINE→PLAN→BUILD→VERIFY→REVIEW→SHIP lifecycle |

## Local Skill Overrides

Add local skill files here as needed. Each local skill should:

1. Have a descriptive name matching its purpose
2. Reference which vendor skill it extends (if any)
3. Document its commands, hooks, and patterns
4. Follow the same governance rules as all other project code
