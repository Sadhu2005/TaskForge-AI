# TaskForge-AI — Real Failures Encountered & Fixes Applied (Deliverable D3)

This ledger documents **every genuine engineering, infrastructure, schema, and test-quality failure** encountered while building and validating TaskForge-AI against `pallets/click@8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) and `harbor==0.25.0`, along with the exact root cause and verified fix.

---

## Summary Table

| ID | Stage | Component | Symptom | Resolution |
|----|-------|-----------|---------|------------|
| `FF-01` | Stage 1 (DEFINE) | Host Python / Harbor CLI | `pip install harbor==0.25.*` failed on Python 3.10 | Provisioned dedicated Python `3.12.10` `.venv`; documented `>= 3.12` in `pyproject.toml` & `SETUP.md` |
| `FF-02` | Stage 1 (DEFINE) | Governance Hooks & Scripts | Broken regexes, literal `\n` in dashboard markdown, missing `loop_count` persistence, CRLF gaps | Fixed & modularized `workboard.mjs`, `workboard-lib.mjs`, `validate-agent-governance.mjs`, `agent-workboard.mjs` + 11 passing `node:test` specs |
| `FF-03` | Stage 2 (PLAN) | Docker Container Baseline | 24 `test_echo_via_pager` Click tests failed inside `python:3.12-slim` | Installed `less` via `apt-get` in `TEMPLATES/Dockerfile.template`; baseline rose to `2,434/2,434` passed under `--network none` |
| `FF-04` | Stage 2 (PLAN) | Harbor 0.25.0 Schema & CLI | `harbor tasks check` removed in `0.25.0`; legacy `[repository]` / `version` TOML keys silently ignored by Pydantic `extra="ignore"` | Rewrote `TEMPLATES/task.toml.template` to `schema_version = "1.4"` + `[metadata]`; added strict `ALLOWED_TASK_TOML_TOP_KEYS` + `Task(task_dir)` validation in Gate 1 |
| `FF-05` | Stage 2 (PLAN) | Windows-to-Linux Line Endings | Windows CRLF in `.sh` scripts causes `/bin/bash^M` container crash (`null` reward) | Enforced LF across `.gitattributes`, `backend/core/fs_utils.py`, `validate-agent-governance.mjs`, and `testing/regression/test_regressions.py` |
| `FF-06` | Stage 2 (PLAN) | Governance Validator Scope | `validate-agent-governance.mjs` scanned `.tmp/click-repo` and flagged upstream Click files (`> 600` lines) | Added `.tmp`, `.venv`, `.worktrees`, `outputs`, `cache`, `tasks` to `SKIP_DIRS` in `validate-agent-governance.mjs` |
| `FF-07` | Stage 4 (VERIFY) | Task 2 (`option-constraint-rules`) | First synthesis attempt failed when `conflicts_with=["--yaml"]` referenced a CLI flag whose Python param was renamed `"as_yaml"` | Added `alias_to_name` flag-to-param resolution in `Command.validate_option_constraints()` and clarified flag normalization in `instruction.md`; re-verified GREEN |
| `FF-08` | Stage 4 (VERIFY) | Gate 5 AST Mutation Testing | Initial mutation run scored `4/5` (80%) on `duration-param-type` and `context-parameter-provenance` — two `flip_boolean` mutants survived | Strengthened `test_duration_param_type.py` (default `allow_zero=False` + one-sided bounds) and `test_context_parameter_provenance.py` (default `include_unset=False` with unset param); both climbed to **5/5 (100%)** |
| `FF-09` | Stage 6 (AUDIT) | Stage 4 Live LLM Synthesizer | `_build_synth_prompt()` blindly truncated target modules at `text[:12000]`, hiding 14/24 real edit anchors inside large Click modules (`src/click/core.py` ~149KB, `src/click/types.py` ~47KB) during live non-replay LLM runs | Replaced truncation with AST-targeted verbatim context extraction (`extract_relevant_source_context()`) + CRLF edit normalization + empty-search guard in `backend/core/solution_synthesizer.py`; **24/24 (100%)** anchors now appear verbatim in live prompts while replay cache reproduces 50/50 task files byte-identically |

---

## Detailed Incident Reports

### `FF-01` — Harbor `0.25.0` Python Version Incompatibility
- **Symptom:** Running `pip install harbor==0.25.*` in the system Python 3.10 environment failed with `No matching distribution found for harbor==0.25.*`.
- **Root Cause:** Harbor `0.25.0` declares `Requires-Python >= 3.12`.
- **Fix Applied:** Created an isolated Python `3.12.10` virtual environment (`.venv`), pinned `requires-python = ">=3.12"` in `pyproject.toml`, pinned `harbor==0.25.0` in `requirements.txt`, and documented the requirement prominently in `SETUP.md`.
- **Verification:** `harbor --version` reports `0.25.0`; all 20 Docker Harbor runs completed cleanly.

### `FF-02` — Pre-Existing Governance Scripts & Hook Defects
- **Symptom:** Initial repository audit revealed: (1) `validate-agent-governance.mjs` rejected forward-ordered `depends_on` edges, failed to enforce LF line endings, and only checked JS/TS files; (2) `workboard.mjs render` wrote literal `\n` characters into `PROJECT_DASHBOARD.md`; (3) `agent-workboard.mjs` did not persist `stop` hook `loop_count` across invocations.
- **Root Cause:** Early scaffold scripts had stubbed regexes and unverified path matching on Windows (`\` vs `/`).
- **Fix Applied:** Refactored workboard utilities into modular `scripts/governance/workboard-lib.mjs` (`<300` lines), enforced POSIX-normalized glob matching, added 600-line checks for `.py`/`.js`/`.mjs`/`.ts`, added CRLF detection for `.sh`/Dockerfile/TOML files, persisted hook state in `.taskforge-ai/hook-state.json`, and wrote 11 real `node:test` suites under `tests/governance/`.
- **Verification:** `npm run check:governance` exits `0` (`0 errors, 0 warnings`); `npm run test:governance` passes `11/11`.

### `FF-03` — Missing `less` Pager Binary Inside `python:3.12-slim` Container
- **Symptom:** When running `pallets/click@8.5.1`'s full pytest suite inside a fresh `python:3.12-slim` container (`--network none`), 24 tests in `tests/test_termui.py::test_echo_via_pager` failed because `less`/`more` was unavailable.
- **Root Cause:** `python:3.12-slim` strips interactive pager utilities by default, whereas Click's pager test suite expects a standard POSIX pager binary.
- **Fix Applied:** Added `less` alongside `git` and `ca-certificates` in `TEMPLATES/Dockerfile.template` (`apt-get install -y --no-install-recommends git ca-certificates less`).
- **Verification:** Re-ran Click `8.5.1` inside Docker with `--network none`: **`2,434 passed, 0 failed`** in `6.58s`.

### `FF-04` — Harbor `0.25.0` CLI & `task.toml` Schema Drift
- **Symptom:** Original template files used obsolete top-level `[repository]` keys, `version = "1.0"`, and assumed a `harbor tasks check` CLI subcommand and `pip install harbor` inside the task container.
- **Root Cause:** In `harbor==0.25.0`: (1) `harbor tasks check` was replaced by an LLM-backed `harbor check`; (2) `TaskConfig` uses `schema_version = "1.4"` and stores custom keys under `[metadata]`, silently discarding unknown top-level keys (`extra="ignore"`); (3) Harbor orchestrates containers from the host, so installing `harbor` inside task images bloats builds and fails on Python `< 3.12`.
- **Fix Applied:** Rewrote all 8 files in `TEMPLATES/` for Harbor `0.25.0` (`schema_version = "1.4"`, `[metadata]`, `[verifier] environment_mode = "shared"`, no `harbor` in `Dockerfile`). Implemented offline Gate 1 validation in `backend/core/harbor_validator.py` using both `tomllib` top-level key allowlist validation (`ALLOWED_TASK_TOML_TOP_KEYS`) and live `harbor.models.task.task.Task(task_dir)` Pydantic parsing, plus regression tests in `testing/regression/test_regressions.py`.
- **Verification:** Pilot task + all 5 production tasks validated with `schema_ok = True` and ran cleanly in Harbor `0.25.0` Docker containers.

### `FF-05` — Windows CRLF Shell Script Hazard
- **Symptom:** Shell scripts generated on Windows hosts default to `\r\n`, causing `solve.sh` and `test.sh` inside Linux Docker containers to fail immediately with `/bin/bash^M: bad interpreter` and a `null` Harbor reward.
- **Root Cause:** Python's default `Path.write_text()` on Windows emits `os.linesep` (`\r\n`).
- **Fix Applied:** Added `.gitattributes` forcing `eol=lf` on `.sh`, `Dockerfile`, `.toml`, `.py`, `.json`, `.md`; built `backend/core/fs_utils.py` (`write_lf_text` using `newline="\n"` + `assert_no_crlf`); added CRLF enforcement to `validate-agent-governance.mjs` and `validate_static_gate()`.
- **Verification:** `npm run check:governance` confirms `58/58` LF-sensitive files have `0` CRLF bytes; all 20 Docker container executions succeeded without interpreter errors.

### `FF-06` — Governance Scanner Traversing Gitignored Upstream Clone
- **Symptom:** After cloning `pallets/click` into `.tmp/click-repo`, `npm run check:governance` flagged Click's own `src/click/core.py` (~3,400 lines) for exceeding the workspace 600-line file limit.
- **Root Cause:** `SKIP_DIRS` in `scripts/governance/validate-agent-governance.mjs` did not initially exclude `.tmp/`.
- **Fix Applied:** Added `.tmp`, `.venv`, `.worktrees`, `outputs`, `cache`, and generated `tasks` packages to `SKIP_DIRS` so the 600-line limit strictly governs TaskForge-AI's own pipeline, scripts, and test code.
- **Verification:** `npm run check:governance` checks all 68 TaskForge-AI code files (`0` oversized; maximum file length `311` lines).

### `FF-07` — Flag-Alias Resolution Edge Case in Task 2 (`option-constraint-rules`)
- **Symptom:** During Stage 5 adversarial test execution for `option-constraint-rules`, specifying `conflicts_with=["--yaml"]` on an option whose Python parameter was renamed via `@click.option("--yaml", "as_yaml", is_flag=True)` failed because constraint lookup initially matched only `param.name` (`"as_yaml"`), not declared CLI flag names (`"--yaml"` -> `"yaml"`).
- **Root Cause:** Click allows an option's CLI flag name (`--yaml`) to differ from its bound Python parameter name (`as_yaml`).
- **Fix Applied:** Built an `alias_to_name` mapping in `Command.validate_option_constraints()` mapping normalized `param.name` AND every normalized flag in `param.opts` / `param.secondary_opts` to the canonical parameter name, and documented this rule unambiguously in `tasks/option-constraint-rules/instruction.md`.
- **Verification:** `tasks/option-constraint-rules` passed RED on base, GREEN on patch, `nop = 0.0`, `oracle = 1.0` (`3/3`), and `5/5` (100%) AST mutation kills.

### `FF-08` — Gate 5 AST Mutation Testing Caught Two Real Untested Default-Argument Gaps
- **Symptom:** On the first full Gate 5 AST mutation sweep across all 5 tasks, 3 tasks scored `100%` (`5/5`), while `duration-param-type` and `context-parameter-provenance` each scored `80%` (`4/5`) with one surviving `flip_boolean` mutant apiece:
  1. `duration-param-type` (`src/click/types.py:1452`): flipping default `allow_zero: bool = False` survived because tests always passed `allow_zero=False` explicitly and never exercised one-sided bounds (`min` without `max`, or `max` without `min`).
  2. `context-parameter-provenance` (`src/click/core.py:959`): flipping default `include_unset: bool = False` survived because the test with an unset parameter explicitly passed `include_unset=False` instead of calling `ctx.parameter_provenance()` with default arguments.
- **Root Cause:** Subtle test-coverage blind spots on default keyword arguments — real bugs an agent could have introduced without failing the original test suites.
- **Fix Applied:** Hardened `test_duration_param_type.py` with explicit default-constructor (`DurationParamType().allow_zero is False`, `"0s"` rejected) and one-sided bound (`min` alone, `max` alone) tests; hardened `test_context_parameter_provenance.py` to assert `list(ctx.parameter_provenance().keys()) == ["alpha"]` with default arguments while `beta` is unset.
- **Verification:** Re-ran Gate 5 AST mutation testing and full Harbor Docker validation (`k=3`): **all 5 tasks achieved 5/5 (100.0%) AST mutation kill rate (25/25 total)** alongside `5/5 nop = 0.0` and `15/15 oracle = 1.0`.

### `FF-09` — Live LLM Synthesis Truncated Large Source Modules at `12,000` Characters
- **Symptom:** Pre-submission audit of `backend/core/solution_synthesizer.py` revealed `_build_synth_prompt()` passed `text[:12000]` (~330 lines) per target module. On `pallets/click` (`src/click/core.py` is `149,005` chars; `src/click/types.py` is `47,335` chars), **14 of 24 real edit anchors (58%)** — including `Option.__init__`, `Command.parse_args`, `Group.*`, `Context.get_parameter_source`, and bottom singletons in `types.py` — fell past char `12,000` and would be invisible to a live LLM running `taskforge run-all` without `--replay`.
- **Root Cause:** Naive prefix slicing did not inspect which classes/methods the specification actually targeted, and `_apply_structured_edits()` did not normalize CRLF line endings or reject empty `search` snippets.
- **Fix Applied:** Implemented general Python AST-targeted verbatim context extraction (`extract_relevant_source_context()`) in `backend/core/solution_synthesizer.py` (always preserving imports header, module tail, and verbatim source of classes/methods referenced in the spec or `public_symbols` within a bounded budget), normalized CRLF in `search`/`replace` edits, rejected empty `search` strings, re-keyed the 5 `synthesize:*:attempt0` entries in `evidence/replay_cache/`, and added 3 TDD tests in `testing/backend-unit/test_solution_synthesizer.py`.
- **Verification:** **24/24 (100%)** real edit anchors across all 5 Click tasks now appear verbatim in live synthesis prompts; `taskforge --replay generate` regenerated all 5 tasks with **0 bytes of diff (50/50 identical files)**; full offline pytest (`56/56`) and governance checks pass.
