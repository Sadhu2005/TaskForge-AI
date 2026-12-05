# Innodata AI Hackathon — Research Documentation

> **Purpose:** Ground-truth verified research on Harbor `0.25.0`, the three compulsory repositories, and the task package contract.
> **Track:** Track 1 — Coding Task Factory
> **Status:** All Phase 0 research questions resolved and verified against `harbor==0.25.0` and Docker `29.9.3`.

---

## 1. Harbor Framework (`0.25.0` — Verified)

### 1.1 Installation & Runtime Constraints
- PyPI package: `harbor==0.25.0` (`pip install "harbor==0.25.*"`)
- **Python requirement:** `requires_python >= 3.12` (verified from PyPI metadata and installed in `.venv` on Python `3.12.10`).
- **Host vs Container:** Harbor runs on the host (orchestrating Docker containers); `harbor` is **never** installed inside the task container's `environment/Dockerfile`.
- Useful CLI commands verified in `0.25.0`:
  - `harbor --version` → `0.25.0`
  - `harbor tasks schema` → outputs canonical `TaskConfig` JSON Schema
  - `harbor tasks init <org/name> --verifier-mode shared` → scaffolds canonical task structure
  - `harbor.models.task.task.Task(path)` → offline programmatic task directory + `TaskConfig` schema validation (`harbor tasks check` was replaced by LLM-based `harbor check` in `0.25.0`)
  - `harbor run -p <task_dir> -a nop -e docker -k 1 -o <out_dir> --no-delete -y` → baseline pass
  - `harbor run -p <task_dir> -a oracle -e docker -k 1 -o <out_dir> --no-delete -y` → oracle pass

### 1.2 Verified Task Package Contract (`harbor/models/task/paths.py` & `config.py`)
- `instruction.md`: Requirement document (only file exposed to evaluated agents).
- `task.toml`: `schema_version = "1.4"`, optional `[task]` (`name = "org/name"`, `version`, `description`, `keywords`, `[[task.authors]]`), `[metadata]` (arbitrary dict holding `repository`, `repository_url`, `base_commit`, `release_tag`, `license`, `variation_axis`, `feature`, `difficulty`, `category`), `[verifier]` (`timeout_sec`, `environment_mode = "shared"`), `[agent]`, `[environment]` (`build_timeout_sec`, `os = "linux"`, `workdir = "/repo"`), `[solution.env]`.
- `environment/Dockerfile`: Builds repository at exact 40-char `base_commit`.
- `solution/solve.sh` (+ `solution/patch.diff`): `OracleAgent` copies `solution/` to `/solution/` and executes `/solution/solve.sh`.
- `tests/test.sh` (+ `grade.py`, `fail_to_pass.json`, `pass_to_pass.json`, `test_<slug>.py`): Verifier copies `tests/` to `/tests/`, executes `/tests/test.sh`, and reads scalar reward from `/logs/verifier/reward.txt`.

### 1.3 Validation Matrix & Reward Math
- **Baseline (`nop`):** Applies no solution → expected reward **`0.0`**.
- **Oracle (`oracle`):** Executes `solution/solve.sh` → expected reward **`1.0`**.
- **Reward Computation:** Any `pass_to_pass` failure forces reward to **`0.0`**; otherwise `passed_fail_to_pass / total_fail_to_pass`. A **`null`** reward indicates a container/runtime crash (e.g., CRLF line endings in `.sh`).

---

## 2. Compulsory Repository Research

| Repository | Language | Domain | Test Runner | Build Speed | Decision |
|------------|----------|--------|-------------|-------------|----------|
| **`pallets/click`** | Python | CLI library | `pytest` | ~6.6s (2,434 tests in `python:3.12-slim`) | **Primary target (locked)** |
| `colinhacks/zod` | TS/JS | Schema validation | `vitest` | Medium (Node + pnpm + build) | Extension adapter stub |
| `open-source-parsers/jsoncpp` | C++ | JSON library | CMake + `ctest` | Slow (C++ compile) | Extension adapter stub |

---

## 3. Phase 0 Research Questions — Resolution Record

1. **Exact `task.toml` schema for Harbor `0.25.0`:** Resolved via `harbor tasks schema` and `harbor tasks init --verifier-mode shared` (`schema_version = "1.4"`, custom repo metadata under `[metadata]`, `[verifier].environment_mode = "shared"`).
2. **Solution format expected by `OracleAgent`:** Resolved via `harbor/agents/oracle.py` — executes `solution/solve.sh` (LF bash script applying `/solution/patch.diff` via `git apply`).
3. **Test & reward format:** Resolved via `tests/test.sh` invoking `tests/grade.py` with pytest node IDs from `fail_to_pass.json` and `pass_to_pass.json`, emitting scalar float to `/logs/verifier/reward.txt` and diagnostics to `/logs/verifier/grade_report.json`.
4. **Locked release tag & `base_commit`:** **`pallets/click` v`8.5.1`** (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, released `2026-11-05`, `BSD-3-Clause`).
5. **Verified Docker base image & OS dependencies:** `python:3.12-slim` with `git` and `less` (needed by Click's 24 `test_echo_via_pager` tests) plus `pytest==8.4.1` — passes **2,434/2,434 tests (0 failed)** in **6.58s** with `--network none`.
