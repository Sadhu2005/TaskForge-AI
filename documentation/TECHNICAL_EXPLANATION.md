# TaskForge-AI — Technical Explanation (Deliverable D4)

> **Track:** Innodata AI Hackathon — Track 1 (Coding Task Factory)  
> **Target Repository:** `pallets/click` release `8.5.1` (`BSD-3-Clause`), locked `base_commit`: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`  
> **Validation Framework:** `harbor==0.25.0` (`schema_version = "1.4"`, Linux Docker containers)

---

## 1. System Architecture & Design Decisions

TaskForge-AI is an automated, closed-loop **8-stage CLI pipeline** (`taskforge`) designed around strict modularity (every code file `< 360` lines, enforced `< 600` lines by CI), deterministic isolation, and zero-trust verification.

### 1.1 Closed-Loop 8-Stage Pipeline

1. **Stage 1 — Repository Ingestion & AST Mapping (`backend/core/repo_ingest.py`, `backend/core/ast_mapper.py`)**
   - Clones or fetches the upstream repository cleanly at the locked 40-character `base_commit` SHA and rejects any dirty working tree (R6).
   - Indexes the Python AST across `src/click/` (`380` public symbols across `17` modules) and recent upstream git history subjects so ideation is grounded in real symbols and cannot re-propose already-existing upstream features (R7).
   - Runs Click's curated baseline pytest suite (`1,222` tests passing in `3.64s`) to lock a clean, deterministic `pass_to_pass` regression set.
2. **Stage 2 — 5-Axis Feature Ideation & Diversity Gate (`backend/core/feature_ideator.py`, `backend/core/diversity_gate.py`)**
   - Produces 5 primary proposals mapped 1-to-1 across 5 orthogonal library axes plus 1 backup candidate.
   - `diversity_gate.py` deterministically enforces: (a) exact 5-axis coverage, (b) zero pairwise public-symbol overlap across tasks, (c) zero collision with existing `380` upstream Click symbols, and (d) an anti-bugfix classifier rejecting fix/patch/CVE/regression proposals (R5, R7, R13).
3. **Stage 3 — Spec-First Generation & Anti-Leakage Linter (`backend/core/spec_generator.py`)**
   - Generates `instruction.md` *before* reference solution synthesis so specifications describe observable contracts rather than patch mechanics.
   - `lint_instruction_markdown()` statically verifies required sections (`Context`, `Objective`, `Public API & Requirements`, `Constraints`, `Examples`, `Verification Guidance`, `Definition of Done`), bans patch/solution leakage markers (`diff --git`, `solve.sh`, `fail_to_pass`), and bans network/credential language (R13).
4. **Stage 4 — Isolated Git Worktree Solution Synthesis (`backend/core/worktree_manager.py`, `backend/core/solution_synthesizer.py`)**
   - Creates a disposable `git worktree` detached at `base_commit`, supplies AST-targeted verbatim source context (`extract_relevant_source_context()`) so live LLMs can inspect classes/methods deep inside large modules (e.g., `src/click/core.py` at 149 KB), applies structured file edits with LF normalization, strips any non-source changes outside `src/`, and executes Click's baseline regression suite inside the worktree.
   - Runs a bounded self-healing repair loop (up to `max_repair_attempts = 3`), extracts a genuine unified `git diff`, and validates `git apply --check` against a pristine worktree before teardown.
5. **Stage 5 — Spec-Driven Adversarial Test Generation (`backend/core/test_generator.py`)**
   - Generates pytest feature tests from `instruction.md`.
   - Enforces a Python AST import guard banning network/HTTP libraries (`requests`, `urllib`, `socket`, `httpx`, `aiohttp`, `boto3`, etc.) (R13).
   - Proves **RED on pristine `base_commit`** (every new test fails before patch) and **GREEN after `git apply`** (every new test passes with patch), extracting exact pytest node IDs into `tests/fail_to_pass.json`.
6. **Stage 6 — Harbor `0.25.0` Package Assembly (`backend/core/package_builder.py`, `TEMPLATES/`)**
   - Renders each task folder from LF-enforced templates (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solve.sh`, `solution/patch.diff`, `tests/test.sh`, `tests/grade.py`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`).
   - Enforces strict LF line endings via `backend/core/fs_utils.py` (preventing Windows `/bin/bash^M` container failures) and validates `task.toml` via Harbor's own Pydantic `Task(task_dir)` model.
7. **Stage 7 — 5-Gate Verification & Mutant-Driven Hardening (`backend/core/harbor_validator.py`, `backend/core/mutation_tester.py`, `backend/core/orchestrator.py`)**
   - Runs all 5 quality gates sequentially (Section 4 below). If Gate 5 AST mutation kill rate falls below `80%`, `orchestrator.py` automatically logs a `FailureRecord` and triggers a targeted test-hardening cycle followed by full Gate 2–5 re-verification.
8. **Stage 8 — Automated Evidence & R14 Telemetry Compiler (`backend/core/evidence_compiler.py`)**
   - Compiles `evidence/VALIDATION_REPORT.md`, `evidence/metrics.json`, and `documentation/MODELS_AND_TOOLS.md` directly from structured `PipelineRunReport` and `outputs/llm_telemetry.jsonl` records.

### 1.2 Why CLI-First (YAGNI)?

Early workspace scaffolding contained unused React (`frontend/`) and FastAPI (`backend/api/`) stubs. Following `ponytail` YAGNI discipline, we removed those stubs in Stage 1 (`DEFINE`) so 100% of engineering effort concentrated on pipeline reliability, Harbor `0.25.0` determinism, AST mutation testing, and reproducible evidence. Every backend module remains cleanly decoupled under `backend/core/` and `backend/services/` should a web UI ever wrap it later.

### 1.3 `RepoAdapter` Extensibility (`backend/core/adapters/`)

Although Track 1 targets `pallets/click` for deep verification, the pipeline isolates all repository-specific details behind the `RepoAdapter` abstract base class (`backend/core/adapters/base.py`):
- **`ClickPythonAdapter` (`click_adapter.py`):** Full production implementation for `pallets/click` (Git clone/checkout, AST scanning, pytest runner, `python:3.12-slim` Docker parameters).
- **`ZodTypeScriptAdapter` (`zod_adapter.py`) & `JsonCppAdapter` (`jsoncpp_adapter.py`):** Registered extension stubs documenting the exact adapter contract for TypeScript (`colinhacks/zod`) and C++ (`open-source-parsers/jsoncpp`) without inflating Track 1 execution scope.

---

## 2. Core Assumptions & Target Repository Selection

### 2.1 Compulsory Repository Trade-Off Analysis

All three Track 1 compulsory repositories were evaluated in Stage 2 (`documentation/architecture/REPO_ANALYSIS.md`):

| Repository | Language | License | Build / Container Profile | Selection Verdict |
|---|---|---|---|---|
| **`pallets/click`** | Python | `BSD-3-Clause` | Pure Python, `python:3.12-slim`, `~6.5s` full suite (`2,434` tests), zero native compiler toolchain | **Selected Primary Target (`8.5.1`)** |
| `colinhacks/zod` | TypeScript | `MIT` | Requires Node/pnpm + TypeScript build step; heavier container layer & slower cold builds | Registered adapter stub (`zod_adapter.py`) |
| `open-source-parsers/jsoncpp` | C++ | `MIT` | Requires `cmake`/C++ compiler toolchain; higher Docker build latency and memory overhead | Registered adapter stub (`jsoncpp_adapter.py`) |

### 2.2 Locked Commit & Baseline Assumptions

- **Release Tag:** `8.5.1` (recent stable release tag on `pallets/click`, avoiding stale commits where proposed features might already exist upstream).
- **Locked `base_commit`:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` — recorded verbatim in every task's `task.toml` `[metadata]` and `environment/Dockerfile`.
- **Offline Container Determinism:** Inside `python:3.12-slim` with `less` installed (see `FF-03` in `evidence/FAILURES_AND_FIXES.md`), Click's full test suite passes `2,434/2,434` with `--network none`. Task grading executes a curated, deterministic 12-file Click `pass_to_pass` suite (`1,231` passed, `1` skipped, `1` xfailed inside Linux Docker containers; `1,222` passed on Windows host due to OS-specific Click skips) alongside each task's `fail_to_pass` tests.
- **Strictly Additive Scope:** Every feature is strictly opt-in and backward-compatible so existing Click APIs, help formatting, and `to_info_dict()` payloads remain 100% unchanged unless callers explicitly opt into the new feature.

---

## 3. Five-Axis Task Variation Strategy (R5)

To guarantee that the 5 generated tasks are **substantively different feature-development tasks** rather than superficial rewordings or parameter tweaks, ideation is partitioned across **5 orthogonal architectural subsystems** of Click:

| Axis | Task Package | Subsystem & Behavioral Paradigm | Primary Modules | New Public APIs |
|---|---|---|---|---|
| **Axis 1 — Parameter Type & Parsing Engine** | `duration-param-type` | Stateless lexical parsing (`timedelta`), unit validation, numeric bounds, metavar/info serialization | `src/click/types.py`, `src/click/__init__.py` | `DurationParamType`, `DURATION` |
| **Axis 2 — Declarative Option Constraint Engine** | `option-constraint-rules` | Cross-parameter graph constraints (`conflicts_with`, `requires_options`) using `ParameterSource` provenance during `parse_args()` | `src/click/core.py` | `Option.conflicts_with`, `Option.requires_options`, `Command.validate_option_constraints` |
| **Axis 3 — Command / Group Dispatch & Lifecycle** | `group-command-aliases` | Stateful command routing table (`_aliases`), decorator forwarding, canonical name resolution, suggestion integration, help annotation | `src/click/core.py` | `Group.add_command_alias`, `Group.resolve_alias`, `Group.get_command_aliases` |
| **Axis 4 — Introspection & Structured Output** | `command-json-schema-export` | Recursive command-tree traversal, JSON-safe default normalization (handling Click `UNSET` & callables), visibility filtering | `src/click/formatting.py`, `src/click/core.py`, `src/click/__init__.py` | `export_command_schema`, `Command.export_schema` |
| **Axis 5 — Context Provenance & Error Diagnostics** | `context-parameter-provenance` | Runtime audit reporting on `Context` + polymorphic structured serialization across the `ClickException` hierarchy | `src/click/core.py`, `src/click/exceptions.py` | `Context.parameter_provenance`, `Context.explicit_params`, `ClickException.to_diagnostic_dict` |

`evidence/diversity_audit.json` programmatically confirms `5/5` distinct axes, `0` pairwise symbol overlaps, `0` collisions against Click's `380` upstream symbols, and `0` bug-fix proposals.

---

## 4. Five-Gate Verification Matrix & AST Mutation Methodology

Every generated task package must clear **all 5 automated gates** before acceptance:

1. **Gate 1 — Static Schema & Integrity Gate:** Enforces zero CRLF bytes across the entire task directory, verifies all 9 required files exist, rejects any `Dockerfile` installing `harbor`, verifies `task.toml` top-level keys against `ALLOWED_TASK_TOML_TOP_KEYS`, checks the 40-char `base_commit` regex, and instantiates `harbor.models.task.task.Task(task_dir)` directly.
2. **Gate 2 — Harbor `nop` Baseline Gate (`reward == 0.0`):** Executes `harbor run -p <task> -a nop -e docker -k 1 --no-delete -y`. Inside the container, `grade.py` runs `pass_to_pass` (must pass) and `fail_to_pass` (must fail without patch), emitting scalar `0.0` to `/logs/verifier/reward.txt`.
3. **Gate 3 — Harbor `oracle` Reference Gate (`reward == 1.0`):** Executes `harbor run -p <task> -a oracle -e docker`. `solve.sh` applies `/solution/patch.diff` via `git apply` inside `/repo`; `grade.py` requires **100% of `pass_to_pass` (`1,231` Linux Docker Click tests) AND 100% of `fail_to_pass`** to pass. Any single regression in `pass_to_pass` forces reward `0.0`.
4. **Gate 4 — Stability Gate (`k=3` Oracle Trials):** Runs 3 independent Docker `oracle` trials (`-k 3`) per task and asserts `[1.0, 1.0, 1.0]` with zero exceptions (`15/15` trials passed across all 5 tasks).
5. **Gate 5 — Diff-Scoped Python AST Mutation Testing (`>= 80%`, achieved `100%`):**
   - `backend/core/mutation_tester.py` parses the unified diff hunks in `solution/patch.diff` to identify exact modified source line ranges, then uses Python's `ast.NodeTransformer` to inject **5 realistic semantic faults per task** scoped strictly to added/modified code:
     - `boundary_shift` (`<` ↔ `<=`, `>` ↔ `>=`, `==` ↔ `!=`)
     - `remove_raise` (replaces validation `raise` with `pass`)
     - `invert_condition` (`if cond:` → `if not (cond):`)
     - `alter_return` (replaces non-`None` `return expr` with `return None`)
     - `flip_boolean` (`True` ↔ `False`, `and` ↔ `or`)
   - Each mutant is written into an isolated Git worktree and evaluated against the task's `fail_to_pass` tests. A mutant is **KILLED** iff pytest fails (non-zero exit).
   - **Real Value Demonstrated (`FF-08`):** Gate 5 genuinely caught two untested default-argument edge cases (`DurationParamType()` default `allow_zero=False` and `Context.parameter_provenance()` default `include_unset=False`) that initially survived at `4/5` (80%). Hardening both test suites raised the final score to **25 / 25 (100.0%) killed** across all 5 tasks.

---

## 5. Reused Components & Model / Tool Choices

- **Reused Libraries & Frameworks:** `harbor==0.25.0` (Docker lifecycle & verifier runtime), `pydantic==2.14.4` (strict schema validation), `openai==3.65.0` (OpenAI-compatible client interface), `python-dotenv==1.2.4`, `requests==2.34.2`, `pytest==9.2.0` / `8.4.1`, Python `ast` / `tomllib` / `subprocess` standard libraries, and `TEMPLATES/` Harbor task templates authored specifically for Harbor `0.25.0` (`schema_version = "1.4"`).
- **LLM Architecture & Deterministic Replay:** `backend/services/llm_client.py` supports OpenAI, OpenRouter, Gemini, Anthropic, and local Ollama via standard OpenAI-compatible env vars, paired with `backend/services/llm_cache.py` (SHA-256 prompt-keyed disk cache). For zero-key offline evaluation, `evidence/replay_cache/` stores 16 prompt-keyed replay entries carrying `"provider": "cursor-agent-replay"` (authored during development by the Cursor IDE Agent under the default cache-key model slot `gpt-4o-mini`, with zero live paid OpenAI calls charged). Cache hits log the cached entry's true `provider` provenance in `outputs/llm_telemetry.jsonl`, and running `TASKFORGE_CACHE_DIR=evidence/replay_cache taskforge --replay run-all` reproduces **50/50 byte-for-byte identical task files** offline.
- **Full Model & Tool Ledger:** Every model slot, replay provenance marker, coding agent, skill, package version, and call telemetry count is declared in [`documentation/MODELS_AND_TOOLS.md`](MODELS_AND_TOOLS.md).

---

## 6. Requirements Traceability Matrix (R1–R14)

| Req | Requirement Summary | How TaskForge-AI Satisfies It | Verification Artifact |
|---|---|---|---|
| **R1** | Automated Coding Task Factory pipeline | End-to-end 8-stage `taskforge` CLI (`ingest`, `ideate`, `generate`, `validate`, `mutate`, `report`, `run-all`) | `backend/cli.py`, `backend/core/orchestrator.py` |
| **R2** | Single compulsory target repository (no forbidden frameworks) | Selected `pallets/click` (`BSD-3-Clause`), evaluated `zod` & `jsoncpp`; zero Django/Flask/FastAPI/React/Java/Kotlin | `documentation/architecture/REPO_ANALYSIS.md` |
| **R3** | Clean pinned starting `base_commit` with passing baseline | Locked `pallets/click@8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`); `2,434/2,434` full Docker tests & `1,222` curated baseline pass | `evidence/baseline_ingest_summary.json`, `tasks/*/task.toml` |
| **R4** | Generate 5 complete, self-contained Harbor `0.25.x` tasks | 5 complete folders under `tasks/` conforming to `harbor==0.25.0` `schema_version = "1.4"` | `tasks/duration-param-type/`, `option-constraint-rules/`, `group-command-aliases/`, `command-json-schema-export/`, `context-parameter-provenance/` |
| **R5** | Substantively different tasks across meaningful variation dimensions | 5 orthogonal Click subsystems verified by `diversity_gate.py` (`0` symbol overlaps) | `evidence/diversity_audit.json`, Section 3 above |
| **R6** | Start from unmodified upstream repository commit | `repo_ingest.py` rejects dirty repos; `worktree_manager.py` creates detached worktrees directly from `base_commit` | `backend/core/repo_ingest.py`, `backend/core/worktree_manager.py` |
| **R7** | Novel additive features (no bug-fixes, no upstream collisions, no PR reversals) | AST symbol index (`380` symbols) + git-history novelty guard + anti-bugfix classifier in `diversity_gate.py` | `backend/core/ast_mapper.py`, `backend/core/diversity_gate.py` |
| **R8** | Clear, unambiguous `instruction.md` without solution leakage | Spec-first generation + `lint_instruction_markdown()` static check + blind-read audit | `tasks/*/instruction.md`, `backend/core/spec_generator.py` |
| **R9** | Validated Harbor `0.25.x` `nop` baseline (`reward == 0.0`) | All 5 tasks verified via Docker `harbor run -a nop`: **5/5 = `0.0`** | `evidence/VALIDATION_REPORT.md`, `evidence/harbor_logs/*/nop/` |
| **R10** | Validated Harbor `0.25.x` `oracle` solution (`reward == 1.0`) | All 5 tasks verified via Docker `harbor run -a oracle -k 3`: **15/15 = `1.0`**, 0 Click regressions | `evidence/VALIDATION_REPORT.md`, `evidence/harbor_logs/*/oracle/` |
| **R11** | High-integrity test suites (mutation testing strongly recommended) | Diff-scoped Python AST mutator across 5 fault operators: **25/25 (100.0%) mutants killed** | `backend/core/mutation_tester.py`, `evidence/VALIDATION_REPORT.md` |
| **R12** | Reproducible setup, execution, and Docker isolation | `SETUP.md`, `requirements.txt`, `pyproject.toml`, LF-enforced Dockerfiles, offline `--replay` reproducing 50/50 files identically | `documentation/user-guides/SETUP.md`, `evidence/replay_cache/` |
| **R13** | Security & safety compliance (no exploits, no network/credentials in tests) | AST import linter bans network libraries in feature tests; Docker baseline verified under `--network none`; env-var-only API keys | `backend/core/test_generator.py`, `backend/core/config.py` |
| **R14** | Full disclosure of all models, agents, frameworks, and tools | Auto-compiled telemetry ledger + complete runtime/tool/agent disclosure | `documentation/MODELS_AND_TOOLS.md` |
