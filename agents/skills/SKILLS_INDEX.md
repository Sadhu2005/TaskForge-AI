# Agent Skills Index — TaskForge-AI

This index documents the agent skills and engineering methodologies used across TaskForge-AI.

## Active Skills & Methodologies

External skill repositories are **not vendored in git** (`.agent-skills/` is gitignored to keep the repository lean and reproducible). Instead, TaskForge-AI uses active user-level Cursor skills alongside documented SDLC practices enforced in `agents/governance/RULES.md` and CI:

| Skill / Methodology | Availability | Purpose in TaskForge-AI |
|---------------------|--------------|-------------------------|
| `ponytail` | Active user-level Cursor skill | YAGNI mindset, minimal diff discipline, lean CLI-first pipeline |
| `ui-ux-pro-max` | Active user-level Cursor skill | Available if an optional UI/report visualizer is added post-Track-1 |
| `superpowers` (TDD discipline) | Adopted via `RULES.md` & `.cursor/rules/` | Strict RED → GREEN → REFACTOR TDD and verification-before-resolve |
| `addyosmani` (SDLC lifecycle) | Adopted via Master Plan & `work-items.json` | 6-stage SDLC: DEFINE → PLAN → BUILD → VERIFY → REVIEW → SHIP |

## Optional Local Vendor Clones

If an agent environment requires local copies under `.agent-skills/` (gitignored), clone read-only references locally:

- `DietrichGebert/ponytail` → `.agent-skills/ponytail/`
- `nextlevelbuilder/ui-ux-pro-max-skill` → `.agent-skills/ui-ux-pro-max/`
- `obra/superpowers` → `.agent-skills/superpowers/`
- `addyosmani/agent-skills` → `.agent-skills/addyosmani-agent-skills/`

## Local Skill Overrides

Copy `agents/skills/LOCAL_SKILL_TEMPLATE.md` to define project-specific skill files when needed. All local skills follow `agents/governance/RULES.md`.
