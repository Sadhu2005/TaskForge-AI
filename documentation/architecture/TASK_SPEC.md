# Innodata AI Hackathon — Task Package Specification (Harbor 0.25.0)

> **Purpose:** Verified Harbor `0.25.0` task package specification and 5-axis variation strategy for `pallets/click`.
> **Track:** Track 1 — Coding Task Factory
> **Constraint:** 5 distinct, substantively different additive feature-development tasks from ONE compulsory repository (`pallets/click`); bug fixes out of scope; features must not exist upstream at `base_commit`.

---

## 1. Verified Harbor 0.25.0 Task Package Structure

Verified directly against `harbor==0.25.0` (`harbor/models/task/paths.py`, `config.py`, and `agents/oracle.py`):

```
tasks/<task_slug>/
├── instruction.md           # Complete requirement spec (ONLY file visible to evaluated agent)
├── task.toml                # Harbor 0.25.0 TaskConfig (schema_version = "1.4", [metadata], [verifier], [agent], [environment], [solution])
├── environment/
│   └── Dockerfile           # Builds repo at exact 40-char base_commit on python:3.12-slim (LF only; NO harbor installed inside)
├── solution/
│   ├── solve.sh             # Executable LF script run by OracleAgent (applies /solution/patch.diff cleanly via git apply)
│   └── patch.diff           # Genuine unified diff generated via `git diff` against pristine base_commit
└── tests/
    ├── test.sh              # Executable LF verifier script mounted at /tests/test.sh (invokes grade.py -> /logs/verifier/reward.txt)
    ├── grade.py             # Runs pass_to_pass + fail_to_pass via pytest, computes exact Track 1 scalar reward
    ├── fail_to_pass.json    # New feature pytest node IDs (must FAIL at baseline nop, PASS at oracle)
    ├── pass_to_pass.json    # Curated/full existing Click pytest node IDs (must PASS at both nop and oracle)
    └── test_<task_slug>.py  # Hidden adversarial feature test suite
```

**Critical Cross-Platform Rule:** Every `.sh`, `.diff`, `.py`, `.toml`, `.json`, and `Dockerfile` file MUST use **LF (`\n`)** line endings. Windows CRLF breaks Linux container execution and causes `null` rewards.

---

## 2. Component Specifications

### 2.1 `instruction.md`
The complete natural-language requirement specification — the **only** file visible to evaluated AI coding systems.

Required sections:
1. **Context** — repository (`pallets/click`), domain, locked `base_commit`, relevant existing Click architecture.
2. **Objective** — concise, unambiguous statement of the additive feature to implement.
3. **Public API & Requirements / Acceptance Criteria** — exact function/class/parameter signatures, observable rules, edge-case behavior, error types.
4. **Constraints** — strictly additive (must not alter default Click behavior or break existing tests), pure Python/Click dependencies only, zero network calls or credentials.
5. **Examples** — concrete input/output and CLI runner invocation examples.
6. **Verification Guidance** — how an implementer can validate behavior locally with `pytest`.
7. **Definition of Done** — all specified behaviors implemented with zero regressions.

Quality gates enforced by `backend/core/spec_generator.py`:
- Zero references to `solution/`, `patch.diff`, `solve.sh`, or hidden test files.
- Self-contained and unambiguous for a blind developer/agent.

### 2.2 `solution/solve.sh` and `solution/patch.diff`
- `solution/patch.diff`: Unified diff extracted via genuine `git diff` inside an isolated `git worktree` checked out at `base_commit`. Contains ONLY production library edits (never test files). Verified with `git apply --check` on a clean clone.
- `solution/solve.sh`: Executable LF bash script run by Harbor's `OracleAgent` (which mounts `solution/` at `/solution/`):
  ```bash
  #!/usr/bin/env bash
  set -euo pipefail
  cd /repo
  git apply --check /solution/patch.diff
  git apply /solution/patch.diff
  ```

### 2.3 `tests/` (`test.sh`, `grade.py`, `fail_to_pass.json`, `pass_to_pass.json`, `test_<slug>.py`)
- Harbor mounts `tests/` at `/tests/` and executes `/tests/test.sh` inside the shared container environment (`[verifier] environment_mode = "shared"`).
- `tests/grade.py` executes:
  1. All `pass_to_pass.json` regression tests (from `/repo`). If **any** regression test fails, reward is immediately forced to **`0.0`**.
  2. All `fail_to_pass.json` feature tests (copied or executed from `/tests/test_<slug>.py` against `/repo`).
  3. Reward = `passed_fail_to_pass / total_fail_to_pass` (i.e., `1.0` when all pass, `0.0` when all fail at baseline).
  4. Writes the scalar float to `/logs/verifier/reward.txt` and rich JSON diagnostics to `/logs/verifier/grade_report.json`.
- Zero external network calls or real credentials (enforced statically via AST import check and container isolation).

### 2.4 `environment/Dockerfile`
- Uses `FROM python:3.12-slim` (never installs `harbor` inside the task container).
- Installs `git`, `less` (required by Click's pager test suite), and pinned `pytest==8.4.1`, clones `https://github.com/pallets/click.git` into `/repo`, checks out the exact 40-character `base_commit`, and installs Click in editable mode (`pip install --no-cache-dir -e .`).

### 2.5 `task.toml`
Verified against Harbor `0.25.0` `TaskConfig`:

```toml
schema_version = "1.4"
artifacts = []

[task]
name = "taskforge/<task_slug>"
version = "1.0.0"
description = "<one-line feature summary>"
keywords = ["python", "cli", "click"]

[[task.authors]]
name = "TaskForge-AI"

[metadata]
repository = "pallets/click"
repository_url = "https://github.com/pallets/click.git"
base_commit = "<40_char_commit_hash>"
release_tag = "8.5.1"
license = "BSD-3-Clause"
variation_axis = "<axis_id>"
feature = "<one-line feature summary>"
difficulty = "medium"
category = "feature-development"

[verifier]
timeout_sec = 300.0
environment_mode = "shared"
collect = []

[agent]
timeout_sec = 300.0

[environment]
network_mode = "public"
build_timeout_sec = 600.0
os = "linux"
workdir = "/repo"
mcp_servers = []

[solution.env]
```

---

## 3. Orthogonal 5-Axis Library Variation Strategy (`pallets/click`)

Because `pallets/click` is a **CLI library** (not an end-user CLI app), every task must be an **additive, library-level capability** absent upstream at `base_commit`. Superficial rewording or breaking existing defaults is rejected by `diversity_gate.py`.

| Axis | Dimension | Primary Click Surface | Example Library Feature Scope |
|------|-----------|-----------------------|-------------------------------|
| **Axis 1** | Parameter Type & Parsing Engine | `src/click/types.py`, `src/click/__init__.py` | New additive `ParamType` class with strict structured parsing, unit/range validation, and typed `BadParameter` diagnostics |
| **Axis 2** | Declarative Option Constraints | `src/click/core.py` (`Option`, `Command.parse_args`) | Opt-in declarative option constraints (e.g., mutually exclusive groups or requires/conflicts rules) validated deterministically during parsing |
| **Axis 3** | Command/Group Dispatch & Lifecycle | `src/click/core.py` (`Group`, `Command`), `decorators.py` | Opt-in `Group` dispatch extension (e.g., command aliases or dry-run/lifecycle hook state tracking) preserving default resolution |
| **Axis 4** | Introspection & Structured Formatting | `src/click/formatting.py`, `src/click/core.py` | Opt-in structured machine-readable command/parameter introspection export (e.g., JSON schema/tree export) without changing default text help |
| **Axis 5** | Context, Defaults & Error Recovery | `src/click/exceptions.py`, `src/click/core.py` (`Context`) | Opt-in contextual error diagnostics / structured error formatting or deterministic unknown-command suggestion / default provenance tracking |

Pairwise Diversity Gate (`diversity_gate.py`) enforces:
1. All 5 axes covered (1 task per axis).
2. Disjoint primary public API entrypoints and non-overlapping behavioral contracts.
3. Zero upstream symbol collision at `base_commit` (checked via AST + git history index).
4. Strictly additive feature classification (no bug fixes, no breaking default changes).

---

## 4. Per-Task 5-Gate Validation Checklist

Before accepting any task package:
- [ ] **Gate 1 (Static & Schema):** LF line endings only; `git apply --check` clean on fresh `base_commit`; Harbor `0.25.0` `Task(task_dir)` / `TaskConfig` schema validation passes with 0 errors; upstream novelty verified; zero network/credential imports.
- [ ] **Gate 2 (RED / Baseline `nop`):** `harbor run -p <task> -a nop -e docker -k 1 --no-delete -y` → `reward == 0.0` (all `pass_to_pass` pass, `fail_to_pass` fail).
- [ ] **Gate 3 (GREEN / Oracle):** `harbor run -p <task> -a oracle -e docker -k 1 --no-delete -y` → `reward == 1.0` (all `fail_to_pass` + all `pass_to_pass` pass, zero regressions).
- [ ] **Gate 4 (Stability):** Repeated container runs (`k=3`) confirm 0% flakiness (`nop == 0.0`, `oracle == 1.0` every run).
- [ ] **Gate 5 (AST Mutation Testing):** Diff-scoped Python AST mutants applied to reference implementation achieve **>= 80% (target 100%) mutation kill rate** against `fail_to_pass`.

---

## 5. Automated AST Mutation Testing Protocol

For each task's `solution/patch.diff`, `backend/core/mutation_tester.py`:
1. Parses changed functions/lines in the patched source files using Python `ast`.
2. Generates 3–5 concrete semantic mutants (e.g., inverted boolean condition, comparison boundary shift, removed exception `raise`, altered return constant, bypassed guard clause).
3. Applies each mutant in an isolated worktree and runs the task's `fail_to_pass` tests.
4. Marks a mutant **KILLED** when `fail_to_pass` fails and **SURVIVED** if all tests still pass.
5. Requires kill rate `>= 80%`; if a mutant survives, triggers an automated test-hardening cycle and re-runs Gates 2–5.
