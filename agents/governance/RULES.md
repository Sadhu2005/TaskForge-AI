# Project Rules — TaskForge-AI

> These rules are mandatory for **all agents** working on this project. When any agent is switched or a new agent is added, the agent must read, adopt, and enforce these rules before writing any code.

---

## 1. Feature Branching Rule

Every new feature, bug fix, or refactor must be developed on its own dedicated branch. **No direct commits to `main`.**

- **Standardized branch naming convention:** `<type>/<scope>-<short-description>`
  - Types: `feature`, `fix`, `refactor`, `docs`, `test`, `chore`, `security`
  - Scopes: `backend`, `harbor`, `testing`, `docs`, `config`, `ci`, `agents`, `api`, `frontend`
  - Example: `feature/backend-core-pipeline`, `feature/harbor-five-click-tasks`, `chore/project-restructuring`

- **Workflow:**
  1. Create branch from `main`: `git checkout -b <type>/<scope>-<short-description>`
  2. Claim corresponding work item via `node scripts/governance/workboard.mjs claim <item-id> <agent-name>`
  3. All tests and governance checks must pass before opening a PR
  4. Resolve work item with verification evidence via `workboard.mjs resolve`
  5. PR must be reviewed and merged cleanly to `main`, then delete the branch

---

## 2. Test-First, All-Pass-Before-Progress Rule (RED → GREEN → REFACTOR)

No implementation step may proceed to the next step until **all** test suites pass:

| Test Type | Directory | Purpose |
|-----------|-----------|---------|
| Unit tests | `testing/unit/` | Individual functions/modules in isolation |
| Backend unit tests | `testing/backend-unit/` | Core pipeline modules and services |
| Integration tests | `testing/integration/` | Worktree, git diff, package builder, Harbor schema |
| Functional tests | `testing/functional/` | CLI workflows and deterministic replay |
| Regression tests | `testing/regression/` | Guards against fixed defects (CRLF, schema, reward math) |
| E2E tests | `testing/e2e/` | End-to-end task package verification |
| Governance tests | `tests/governance/` | Workboard, Cursor hooks, governance validator |

**Gate:** `all tests pass` → proceed to next implementation step.

---

## 3. File Size Limit Rule (600 Lines)

Every code file must be **under 600 lines**. This applies to all languages (Python, JavaScript, TypeScript, etc.).

- If a file approaches 450–600 lines, modularize into focused, cohesive modules.
- CI and `npm run check:governance` enforce this limit automatically.

---

## 4. Architecture & Scope Discipline (CLI-First YAGNI + Conditional API Versioning)

TaskForge-AI follows a **CLI-first Python pipeline architecture** focused on Innodata AI Hackathon Track 1 deliverables (D1–D5):

- Prefer minimal, clean, testable modules (YAGNI / `ponytail`).
- **Conditional HTTP API Versioning:** If HTTP API routes are introduced under `backend/api/`, they must use versioned URLs (`/api/v0/` experimental, `/api/v1/` stable). Unused HTTP/frontend stubs must not be carried in the repository.
- **LF Line Endings:** All Harbor task scripts (`*.sh`), patches (`*.diff`), Dockerfiles, TOML, and Python files must use LF (`\n`), never CRLF.

---

## 5. Agent Governance & Skill Propagation

All agents working on this project follow the same rules:

1. Read `AGENTS.md`, `agents/governance/RULES.md`, and `.cursor/rules/taskforge-execution-governance.mdc`.
2. Respect the workflow methodologies documented in `agents/skills/SKILLS_INDEX.md` (ponytail YAGNI, superpowers TDD, addyosmani DEFINE→PLAN→BUILD→VERIFY→REVIEW→SHIP).
3. No agent may bypass claim-before-edit, branching, testing, LF enforcement, or file-size rules.

---

## 6. Enforcement

- CI/CD enforces tests, governance validation, LF compliance, and the 600-line limit via `.github/workflows/ci.yml` and `.github/workflows/governance.yml`.
- Cursor lifecycle hooks enforce claim tracking via `.cursor/hooks/agent-workboard.mjs`.
