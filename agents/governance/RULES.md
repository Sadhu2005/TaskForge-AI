# Project Rules — TaskForge-AI

> These rules are mandatory for **all agents** working on this project. When any agent is switched or a new agent is added, the agent must read, adopt, and enforce these rules before writing any code.

---

## 1. Feature Branching Rule

Every new feature, bug fix, or refactor must be developed on its own dedicated branch. **No direct commits to `main`.**

- **Branch naming convention:**
  - `feature/<short-description>` — new feature
  - `fix/<issue-description>` — bug fix
  - `refactor/<area>` — code refactoring
  - `docs/<topic>` — documentation changes
  - `test/<topic>` — test additions/changes

- **Workflow:**
  1. Create branch from `main`: `git checkout -b feature/<name>`
  2. All work happens exclusively on that branch
  3. All tests must pass before opening a PR
  4. PR must be reviewed and approved before merging to `main`
  5. Delete the branch after merge

---

## 2. Test-First, All-Pass-Before-Progress Rule

No implementation step may proceed to the next step until **all** test suites pass:

| Test Type | Directory | Purpose |
|-----------|-----------|---------|
| Unit tests | `testing/unit/` | Individual functions/modules in isolation |
| Backend unit tests | `testing/backend-unit/` | Backend-specific business logic |
| Integration tests | `testing/integration/` | Module-to-module communication |
| Functional tests | `testing/functional/` | End-user feature behavior |
| Regression tests | `testing/regression/` | Existing functionality still works |
| E2E tests | `testing/e2e/` | Full system flow end-to-end |

**Gate:** `all tests pass` → proceed to next implementation step.

---

## 3. File Size Limit Rule (600 Lines)

Every code file must be **under 600 lines**. This applies to all languages (Python, TypeScript, JavaScript, etc.).

- If a file approaches or exceeds 600 lines, it **must be modularized** into smaller, focused files/modules.
- Split by concern (e.g., `auth.py`, `validation.py`, `models.py`).
- This rule helps with debugging, maintainability, and agent comprehension.

---

## 4. Agent Governance Rule (Universal Rule Propagation)

All agents working on this project must follow the same rules. When any agent is switched or a new agent is added:

1. The agent **must copy and adopt** `agents/governance/RULES.md` and `AGENTS.md`
2. All agent-skill configurations in `.agent-skills/` apply uniformly to all agents
3. No agent may bypass branching, testing, or file-size rules
4. The agent must verify it has read and understood the rules before making any changes

---

## 5. Agent-Skill Rule

The following agent skills are integrated into this project and must be respected:

| Skill | Source | Location |
|-------|--------|----------|
| ponytail | DietrichGebert/ponytail | `.agent-skills/ponytail/` |
| ui-ux-pro-max-skill | nextlevelbuilder/ui-ux-pro-max-skill | `.agent-skills/ui-ux-pro-max/` |
| superpowers | obra/superpowers | `.agent-skills/superpowers/` |
| agent-skills | addyosmani/agent-skills | `.agent-skills/addyosmani-agent-skills/` |

Each skill provides commands, hooks, and patterns that agents should use where applicable.

---

## 6. Enforcement

- CI/CD pipeline enforces: test pass, file size limit, branch protection
- Any agent that violates these rules must have their changes reverted and re-submitted following the rules