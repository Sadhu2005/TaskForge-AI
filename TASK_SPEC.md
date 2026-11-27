# Innodata AI Hackathon — Task Package Specification

> **Purpose:** Detailed spec for each of the 5 task packages, per Harbor 0.25.x.  
> **Track:** Track 1 — Coding Task Factory  
> **Constraint:** 5 distinct, substantively different feature-development tasks from ONE repository; bug fixes out of scope; features must not exist upstream at base_commit.

---

## 1. Task Package Directory Structure

Each task lives in its own folder:

```
tasks/<task_id>/
├── instruction.md       # Requirement document (only file the AI sees)
├── solution/            # Reference implementation patch
│   └── patch.diff       # Unified diff applied at oracle pass
├── tests/               # Test definitions
│   ├── fail_to_pass.json    # New feature tests (fail@baseline, pass@oracle)
│   ├── pass_to_pass.json    # Existing regression tests (pass@both)
│   └── <test files>         # Optional: test runner/config
├── environment/         # Docker build context

---

## 3. The 5 Tasks — Variation Strategy

Tasks must be **substantively different** in behaviour, rules, or interactions. Simple rewording or renaming does **not** count.

| Task | Variation Dimension | Example Feature (click) | Distinction |
|------|---------------------|-------------------------|-------------|
| Task 1 | New option / flag type | Add `--count` integer option with range validation | New parameter type + validation rule |
| Task 2 | New subcommand | Add `hello` subcommand that prints a greeting | New command surface / interaction |
| Task 3 | Behaviour change | Make existing option case-insensitive by default | Altered behaviour of existing feature |
| Task 4 | Output format | Add `--format json` output mode for a command | New output representation |
| Task 5 | Error handling | Add custom error message + exit code for invalid input | New error-handling rule |

Each task:
- Has its own `instruction.md`, `solution/`, `tests/`, `environment/`, `task.toml`.
- Is validated independently via nop + oracle passes.
- Feature does not exist upstream at `base_commit`.

---

## 4. Per-Task Validation Checklist

Before submitting a task package, confirm:

- [ ] `instruction.md` is complete and unambiguous
- [ ] `solution/patch.diff` applies cleanly on fresh `base_commit` clone
- [ ] `fail_to_pass.json` tests fail at baseline (nop → reward 0.0)
- [ ] `fail_to_pass.json` tests pass after oracle (oracle → reward 1.0)
- [ ] `pass_to_pass.json` tests pass at both baseline and oracle
- [ ] No test requires external network or real credentials
- [ ] Feature does not exist upstream at `base_commit`
- [ ] `task.toml` has correct repo URL and full 40-char `base_commit`
- [ ] `environment/Dockerfile` builds successfully
- [ ] Task is substantively different from the other 4 tasks

---

## 5. Mutation Testing (Strongly Recommended)

To satisfy the "Validation Evidence" judging criterion:
1. Take the reference solution.
2. Deliberately introduce a bug (mutant) — e.g., invert a condition, remove a validation.
3. Run the `fail_to_pass` tests against the mutant.
4. Confirm the feature tests **fail** → proves the tests detect broken implementations.
5. Document the mutants and results in validation evidence.


### 2.3 tests/ (fail_to_pass.json & pass_to_pass.json)

**fail_to_pass.json** — list of new feature tests:
- Must **fail** at baseline (nop) pass → proves the feature is genuinely new.
- Must **pass** after oracle applies the solution → proves the solution works.
- Format example:
```json
[
  "tests/test_new_feature.py::test_feature_accepts_valid_input",
  "tests/test_new_feature.py::test_feature_rejects_invalid_input"
]
```

**pass_to_pass.json** — list of existing regression tests:
- Must **pass** at both baseline and oracle.
- Derived from the repo's existing test suite at `base_commit`.
- Exclude flaky, timing-dependent, or network-dependent tests.
- Format example:
```json
[
  "tests/test_existing.py::test_existing_behavior",
  "tests/test_existing.py::test_another_existing_behavior"
]
```

Rules:
- If any pass_to_pass test fails → reward forced to 0.0.
- fail_to_pass must actually test the new feature (not trivial/always-passing).
- Tests must not require external network access or real credentials (security scope R13).

### 2.4 environment/ (Dockerfile)
- Builds the repository starting at the recorded `base_commit`.
- Installs the repo's language, dependencies, and test runner.
- Example for click (Python):
```dockerfile
FROM python:3.11-slim
WORKDIR /repo
RUN pip install "harbor==0.25.*" pytest
COPY . /repo
RUN pip install -e .
```
- Pin all dependency versions for reproducibility (judging criterion: Repeatability).
- Optimize layer caching to avoid Docker build timeouts.

### 2.5 task.toml
Metadata including:
- Repository URL and name
- `base_commit`: full 40-character commit hash (starting commit)
- Licensing information
- Any Harbor-specific fields required by 0.25.x

Example:
```toml
[repository]
name = "pallets/click"
url = "https://github.com/pallets/click"

[task]
base_commit = "<40-char hash>"
feature = "new CLI option: --strict-mode"

[license]
id = "BSD-3-Clause"
```

> Note: Confirm exact task.toml schema expected by Harbor 0.25.x in Phase 0 (open research question).

│   └── Dockerfile       # Builds repo at base_commit
└── task.toml            # Task metadata (repo, base_commit, license)
```

---

## 2. Component Specifications

### 2.1 instruction.md
The complete requirement document. This is the **only** file visible to the AI coding system being evaluated.

Required sections:
1. **Context** — repository, domain, base_commit, what exists today.
2. **Objective** — the new feature or behaviour change to implement (one clear statement).
3. **Requirements / Acceptance Criteria** — precise, testable behaviors.
4. **Constraints** — what must NOT change; language/dependencies; no external network/credentials.
5. **Examples** — example inputs and expected outputs.
6. **Test commands** — how to run the new tests (e.g., `pytest tests/<file>::<test>`).
7. **Definition of done** — fail_to_pass tests pass; pass_to_pass tests still pass.

Quality gates:
- Unambiguous — a second developer should be able to implement from this file alone.
- No references to the solution/patch.
- No reliance on unreleased upstream features.

### 2.2 solution/ (Reference Implementation Patch)
- Format: unified diff (`git diff` / `git format-patch` style) applicable to the repo at `base_commit`.
- Must implement exactly what `instruction.md` requires — nothing more, nothing less.
- Must apply cleanly on a fresh clone of `base_commit` (`git apply --check`).
- Must make all `fail_to_pass.json` tests pass and all `pass_to_pass.json` tests still pass.
