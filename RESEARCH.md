# Innodata AI Hackathon — Research Documentation

> **Purpose:** Consolidated research on Harbor 0.25.x, the three compulsory repositories, and the task package specification.  
> **Track:** Track 1 — Coding Task Factory  
> **Status:** Research complete (baseline for implementation)

---

## 1. Harbor Framework (v0.25.x)

### 1.1 What Harbor Is
Harbor is the evaluation framework used by the hackathon judges. It builds every task environment and executes all tests inside **isolated Docker containers**. Participants install it via:

```
pip install "harbor==0.25.*"
```

### 1.2 Validation Matrix (Two Passes)

| Pass | Command | Applies solution? | Expected reward | Meaning |
|------|---------|-------------------|-----------------|---------|
| Baseline (nop) | `harbor run -p <task_dir> -a nop -k 1 -o <out_dir> --no-delete -y` | No | 0.0 | Repository untouched; feature tests fail, existing regression tests pass |
| Oracle (oracle) | `harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y` | Yes | 1.0 | Reference implementation applied; all feature + regression tests pass |

### 1.3 Reward Computation Rules
- If **any regression test fails** → reward is **0.0**
- If **all feature tests pass** → reward is **1.0**
- Otherwise → reward = share of passing feature tests
- A **null reward** indicates an environmental crash

### 1.4 Key Operational Notes
- Harbor builds the Docker image from `environment/Dockerfile` starting at the recorded `base_commit`.
- Tests run inside the container using the repo's own language, dependencies, and test runner.
- `--no-delete -y` keeps the container/output for inspection and log capture.
- All validation must be repeatable in a standardized Docker environment (judging criterion: Implementation & Repeatability).

### 1.5 Research Sources
- Hackathon Participant Guide & Technical Specifications (provided submission guidelines file)
- Harbor SWE-bench-style adapter conventions (`tests/fail_to_pass.json`, `tests/pass_to_pass.json`)

---

## 2. Compulsory Repository Research

Participants must choose exactly one. Arbtirary repositories, and Django/Flask/FastAPI/React/Java/Kotlin projects, are **not permitted**.

### 2.1 pallets/click
| Attribute | Detail |
|-----------|--------|
| Language | Python |
| Core domain | Toolkit for building command-line interfaces |
| Test runner | pytest |
| Dev commands | `pip install -e .` and `pytest` |
| Build complexity | Low — pure Python, no compile step |
| Docker image | Small, fast (python base image) |
| Task ideation surface | CLI options, argument types, validation, help formatting, subcommands, context handling |

### 2.2 colinhacks/zod
| Attribute | Detail |
|-----------|--------|
| Language | JavaScript / TypeScript |
| Core domain | Schema-validation library |
| Test runner | vitest |
| Dev commands | Node.js, `pnpm install && pnpm build`, and `vitest` |
| Build complexity | Medium — Node/pnpm install + TypeScript build step |
| Docker image | Medium — node base image, pnpm, build artifacts |
| Task ideation schema | Schema methods, refinement, coercion, custom error messages, object/array schemas |

### 2.3 open-source-parsers/jsoncpp
| Attribute | Detail |
|-----------|--------|
| Language | C++ |
| Core domain | JSON library (reader/writer) |
| Test runner | CMake + ctest |
| Dev commands | C++ compiler, CMake, ctest |
| Build complexity | High — compiler + CMake configure/build; slow feedback loop |
| Docker image | Large — build-essential, cmake, g++/clang |
| Task ideation surface | JSON parsing options, writer formatting, reader strictness, allocator, error handling |

---

## 3. Task Package Specification (Harbor 0.25.x)

Each task is contained in a single folder with five core components:

| Component | Path | Purpose |
|-----------|------|---------|
| Requirement document | `instruction.md` | Only file visible to the AI coding system being evaluated. Complete requirement doc. |
| Reference implementation | `solution/` | Code patch (diff) that implements the feature. Applied during oracle pass. |
| Tests | `tests/` | New feature tests + existing regression test lists + test runners. Includes `fail_to_pass.json` and `pass_to_pass.json`. |
| Environment | `environment/Dockerfile` | Builds the repository starting at the recorded commit. |
| Metadata | `task.toml` | Task metadata: repo details, base commit hash, licensing. |

### 3.1 task.toml Fields (per guidelines)
- Repository details (URL, name)
- `base_commit`: full 40-character commit hash (starting commit)
- Licensing information
- Generated features must not exist upstream at `base_commit`

### 3.2 Test Files (SWE-bench-style)
- `tests/fail_to_pass.json`: list of new feature tests that should fail at baseline and pass after oracle
- `tests/pass_to_pass.json`: list of existing regression tests that should pass at both baseline and oracle

---

## 4. Repo Selection Rationale (Summary)

| Criterion | click | zod | jsoncpp |
|-----------|-------|-----|---------|
| Team language fit | Python (likely) | TS/JS | C++ |
| Docker build speed | Fast | Medium | Slow |
| Iteration cycle | Fast | Medium | Slow |
| Feature surface | Rich (CLI) | Rich (schemas) | Moderate (JSON) |
| Recommended for Phase 0 | ✅ Yes | Stretch | Stretch |

**Recommendation:** Start with **pallets/click** to de-risk the Docker/Harbor environment and achieve a fast validation loop. Replicate for zod/jsoncpp only if time permits.

---

## 5. Open Research Questions (to resolve in Phase 0)

1. Confirm exact `task.toml` schema expected by Harbor 0.25.x (sample file needed).
2. Confirm patch format expected in `solution/` (unified diff vs. git diff).
3. Confirm how `fail_to_pass.json` / `pass_to_pass.json` test IDs are formatted (node IDs vs. file paths).
4. Select specific release tag for `base_commit` for each candidate repo.
5. Confirm Docker base images officially supported by Harbor 0.25.x.
