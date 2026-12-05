# TaskForge-AI — Automated Coding Task Factory (Track 1)

[![CI Pipeline](https://github.com/Sadhu2005/TaskForge-AI/actions/workflows/ci.yml/badge.svg)](https://github.com/Sadhu2005/TaskForge-AI/actions/workflows/ci.yml)
[![Governance](https://github.com/Sadhu2005/TaskForge-AI/actions/workflows/governance.yml/badge.svg)](https://github.com/Sadhu2005/TaskForge-AI/actions/workflows/governance.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![Harbor](https://img.shields.io/badge/harbor-0.25.0-purple)
![Tasks](https://img.shields.io/badge/tasks-5%2F5%20verified-brightgreen)
![Mutation](https://img.shields.io/badge/AST%20mutation%20kill-100%25-brightgreen)

**TaskForge-AI** is a closed-loop CLI pipeline built for the **Innodata AI Hackathon — Track 1 (Coding Task Factory)**. Point it at a locked commit of an open-source repository and it automatically:

1. Maps the codebase with Python AST analysis.
2. Ideates **5 substantively different, additive feature tasks** across 5 orthogonal engineering axes.
3. Writes a clear spec (`instruction.md`) for each task **before** writing any code.
4. Synthesizes and verifies a reference patch inside an isolated `git worktree`.
5. Generates adversarial tests that must fail on the original code and pass with the patch.
6. Packages each task as a **Harbor `0.25.0`** Docker benchmark.
7. Proves every task through a **5-gate quality matrix** — including Harbor `nop = 0.0`, `oracle = 1.0` over 3 stability runs, and diff-scoped AST mutation testing.

---

## Contents

- [Results at a glance](#results-at-a-glance)
- [System design](#system-design)
- [How the solution works](#how-the-solution-works)
- [The 5-gate verification matrix](#the-5-gate-verification-matrix)
- [Anatomy of a generated task](#anatomy-of-a-generated-task)
- [End-to-end setup](#end-to-end-setup)
- [CI/CD pipeline](#cicd-pipeline)
- [Why this solution is feasible](#why-this-solution-is-feasible)
- [Deliverables index (D1–D5)](#deliverables-index-d1d5)
- [Repository structure](#repository-structure)

---

## Results at a glance

| Item | Value |
|------|-------|
| Target repository | [`pallets/click`](https://github.com/pallets/click) release `8.5.1` (`BSD-3-Clause`) |
| Locked `base_commit` | `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` |
| Evaluation framework | `harbor==0.25.0` (`schema_version = "1.4"`, Linux Docker containers) |
| Tasks generated and verified | **5 / 5** |
| Harbor `nop` (no solution) | **5 / 5 = `0.0`** |
| Harbor `oracle` (reference solution, 3 runs each) | **15 / 15 = `1.0`** |
| AST mutants killed | **25 / 25 (100%)** |
| Click regressions introduced | **0** (`1,231` passed in Linux Docker `pass_to_pass`; `1,222` on Windows host across 12 curated Click test files) |
| Offline reproducibility | **50 / 50 task files byte-identical** via `--replay` |

| # | Task | Variation axis | Click modules touched | `nop` | `oracle` (×3) | Mutation kill |
|---|------|----------------|-----------------------|-------|---------------|---------------|
| 1 | [`duration-param-type`](tasks/duration-param-type/) | Parameter type & parsing | `types.py`, `__init__.py` | `0.0` | `1.0` ×3 | 5/5 |
| 2 | [`option-constraint-rules`](tasks/option-constraint-rules/) | Declarative option constraints | `core.py` | `0.0` | `1.0` ×3 | 5/5 |
| 3 | [`group-command-aliases`](tasks/group-command-aliases/) | Command dispatch & lifecycle | `core.py` | `0.0` | `1.0` ×3 | 5/5 |
| 4 | [`command-json-schema-export`](tasks/command-json-schema-export/) | Introspection & structured output | `formatting.py`, `core.py`, `__init__.py` | `0.0` | `1.0` ×3 | 5/5 |
| 5 | [`context-parameter-provenance`](tasks/context-parameter-provenance/) | Context & error diagnostics | `core.py`, `exceptions.py` | `0.0` | `1.0` ×3 | 5/5 |

Full logs: [`evidence/VALIDATION_REPORT.md`](evidence/VALIDATION_REPORT.md) · raw Harbor output: [`evidence/harbor_logs/`](evidence/harbor_logs/)

---

## System design

### High-level architecture

The pipeline is a set of small, single-purpose modules (each under 360 lines) wired together by one orchestrator. Everything repository-specific sits behind a `RepoAdapter` interface, and every LLM call goes through one provider-agnostic client backed by a deterministic disk cache.

```mermaid
flowchart TB
    subgraph USER["Operator / Judge"]
        CLI["taskforge CLI<br/>ingest · ideate · generate · validate · mutate · report · run-all"]
    end

    subgraph CORE["Pipeline Core (backend/core)"]
        ORCH["Orchestrator<br/>checkpoints + failure capture"]
        INGEST["Repo Ingest + AST Mapper"]
        IDEATE["Feature Ideator + Diversity Gate"]
        SPEC["Spec Generator + Anti-Leakage Linter"]
        SYNTH["Worktree Manager + Solution Synthesizer"]
        TESTGEN["Adversarial Test Generator"]
        PKG["Harbor Package Builder"]
        VALID["Harbor Validator (Gates 1-4)"]
        MUT["AST Mutation Tester (Gate 5)"]
        EVID["Evidence Compiler"]
    end

    subgraph ADAPT["Repo Adapters (backend/core/adapters)"]
        CLICK["ClickPythonAdapter (production)"]
        ZOD["ZodAdapter (stub)"]
        JSONCPP["JsonCppAdapter (stub)"]
    end

    subgraph SVC["Services (backend/services)"]
        LLM["LLM Client<br/>OpenAI · OpenRouter · Gemini · Anthropic · Ollama"]
        CACHE[("SHA-256 Replay Cache<br/>evidence/replay_cache")]
    end

    subgraph EXT["External Systems"]
        GIT[("pallets/click @ cf19179e")]
        DOCKER["Docker Engine"]
        HARBOR["Harbor 0.25.0 CLI"]
    end

    subgraph OUT["Outputs"]
        TASKS[("tasks/ — 5 Harbor packages")]
        EVIDENCE[("evidence/ — reports, logs, metrics")]
    end

    CLI --> ORCH
    ORCH --> INGEST --> IDEATE --> SPEC --> SYNTH --> TESTGEN --> PKG --> VALID --> MUT --> EVID
    INGEST -.uses.-> CLICK
    SYNTH -.uses.-> CLICK
    TESTGEN -.uses.-> CLICK
    CLICK --> GIT
    ZOD -.future.-> GIT
    JSONCPP -.future.-> GIT
    IDEATE --> LLM
    SPEC --> LLM
    SYNTH --> LLM
    TESTGEN --> LLM
    LLM <--> CACHE
    VALID --> HARBOR --> DOCKER
    PKG --> TASKS
    EVID --> EVIDENCE
```

### Key design decisions

| Decision | Why |
|----------|-----|
| **CLI-first, no web UI** | Every hour goes into pipeline correctness and evidence, which is what the judging weights most. |
| **Spec written before code** | The `instruction.md` describes observable behaviour, not the patch, so it cannot leak the solution. |
| **Isolated `git worktree` per task** | The upstream clone is never modified; every patch is a genuine `git diff` checked with `git apply --check`. |
| **RED-then-GREEN test proof** | Every generated test must fail on the original commit and pass with the patch, so no test is tautological. |
| **SHA-256 replay cache** | Judges can regenerate all 5 tasks offline with no API key, and live runs never pay twice for the same prompt. |
| **Diff-scoped AST mutation testing** | Proves the tests catch real logic bugs in the new code, not just that they run. |
| **`RepoAdapter` abstraction** | `zod` (TypeScript) and `jsoncpp` (C++) can be added without touching the pipeline core. |
| **Strict LF line endings everywhere** | Windows CRLF in shell scripts crashes Linux containers with a `null` Harbor reward. |

---

## How the solution works

### Pipeline sequence (one task)

```mermaid
sequenceDiagram
    autonumber
    participant O as Orchestrator
    participant R as Repo Ingest
    participant I as Ideator
    participant L as LLM + Cache
    participant S as Spec Generator
    participant W as Git Worktree
    participant T as Test Generator
    participant P as Package Builder
    participant H as Harbor + Docker
    participant M as Mutation Tester

    O->>R: Clone pallets/click, checkout base_commit
    R-->>O: 380 AST symbols, 1,222 baseline tests passing
    O->>I: Ideate 5 orthogonal features (+1 backup)
    I->>L: Prompt grounded in real AST surface
    L-->>I: Proposals (cached by SHA-256)
    I-->>O: Diversity gate passed (0 overlaps, 0 upstream collisions)
    O->>S: Write instruction.md first
    S-->>O: Lint passed (required sections, no leakage, no network)
    O->>W: Create detached worktree at base_commit
    W->>L: Request source edits
    W->>W: Run Click regression suite (repair loop, max 3 attempts)
    W-->>O: patch.diff (git apply --check OK)
    O->>T: Generate feature tests from spec
    T->>W: Run tests on pristine base (must FAIL)
    T->>W: Run tests with patch (must PASS)
    T-->>O: fail_to_pass.json node IDs
    O->>P: Render Harbor 0.25.0 package (LF enforced)
    O->>H: harbor run -a nop
    H-->>O: reward 0.0
    O->>H: harbor run -a oracle -k 3
    H-->>O: reward 1.0, 1.0, 1.0
    O->>M: Inject 5 AST mutants into patched lines
    M-->>O: Kill rate (must be at least 80%)
    alt kill rate below 80%
        O->>T: Harden tests using surviving mutants, re-run Gates 2-5
    end
```

### The 8 stages

| Stage | Module | What it does | Output |
|-------|--------|--------------|--------|
| 1. Ingest | `repo_ingest.py`, `ast_mapper.py` | Clean clone at the locked SHA, rejects dirty trees, indexes public symbols, runs baseline tests | `outputs/repo_context.json` |
| 2. Ideate | `feature_ideator.py`, `diversity_gate.py` | Proposes one feature per axis; rejects overlaps, upstream collisions, and bug-fix ideas | `outputs/proposals.json` |
| 3. Spec | `spec_generator.py` | Writes `instruction.md` and lints it for required sections, leakage, and network/credential language | `instruction.md` |
| 4. Synthesize | `worktree_manager.py`, `solution_synthesizer.py` | Applies edits in an isolated worktree, self-heals up to 3 times, keeps only `src/` changes | `solution/patch.diff` |
| 5. Test | `test_generator.py` | Generates tests, blocks network imports, proves RED on base and GREEN on patch | `tests/test_*.py`, `fail_to_pass.json` |
| 6. Package | `package_builder.py` | Renders the Harbor 0.25.0 folder from `TEMPLATES/` with LF line endings | `tasks/<slug>/` |
| 7. Verify | `harbor_validator.py`, `mutation_tester.py` | Runs Gates 1–5; triggers one automatic test-hardening cycle if mutants survive | Gate results |
| 8. Report | `evidence_compiler.py` | Compiles validation report, metrics, and model/tool disclosures | `evidence/`, `MODELS_AND_TOOLS.md` |

### The 5 variation axes

Each task targets a different Click subsystem with a different behavioural paradigm, so no two tasks are rewordings of each other.

```mermaid
mindmap
  root((pallets/click 8.5.1))
    Axis 1 Parameter Parsing
      DurationParamType
      timedelta parsing, bounds
    Axis 2 Option Constraints
      conflicts_with
      requires_options
    Axis 3 Dispatch and Lifecycle
      Group command aliases
      alias resolution and help
    Axis 4 Introspection
      export_command_schema
      JSON-safe command tree
    Axis 5 Context and Errors
      parameter_provenance
      to_diagnostic_dict
```

---

## The 5-gate verification matrix

A task is accepted only if it passes every gate. The diagram also shows the automatic hardening loop that Gate 5 triggers.

```mermaid
flowchart LR
    START(["Generated task package"]) --> G1
    G1{"Gate 1<br/>Schema + LF<br/>+ Harbor Task model"} -->|pass| G2
    G2{"Gate 2<br/>harbor run -a nop<br/>reward = 0.0"} -->|pass| G3
    G3{"Gate 3<br/>harbor run -a oracle<br/>reward = 1.0<br/>0 regressions"} -->|pass| G4
    G4{"Gate 4<br/>Stability k = 3<br/>all = 1.0"} -->|pass| G5
    G5{"Gate 5<br/>AST mutation<br/>kill rate at least 80%"} -->|pass| OK(["Task accepted"])
    G5 -->|mutants survive| HARDEN["Harden tests using<br/>surviving mutants"]
    HARDEN --> G2
    G1 -->|fail| REJECT(["Rejected / regenerated"])
    G2 -->|fail| REJECT
    G3 -->|fail| REJECT
    G4 -->|fail| REJECT
```

| Gate | Check | How it is enforced |
|------|-------|--------------------|
| 1 | Structure and schema | All 9 required files present, zero CRLF bytes, no `harbor` inside the Dockerfile, allowed `task.toml` keys only, 40-char SHA, and Harbor's own `Task(task_dir)` model parses the folder |
| 2 | Baseline is broken | `harbor run -a nop` must score `0.0` — feature tests fail without the patch |
| 3 | Solution is correct | `harbor run -a oracle` must score `1.0` — all feature tests and all Click regression tests pass |
| 4 | Results are stable | 3 independent oracle trials, all `1.0` |
| 5 | Tests catch real bugs | 5 AST mutants (`boundary_shift`, `remove_raise`, `invert_condition`, `alter_return`, `flip_boolean`) injected only into the patched lines; at least 80% must be killed |

**Grading rule inside every container (`tests/grade.py`):** any `pass_to_pass` (Click regression) failure forces reward `0.0`; otherwise reward = fraction of `fail_to_pass` feature tests that pass.

> Gate 5 caught two real gaps during development: tests for `duration-param-type` and `context-parameter-provenance` never exercised default arguments, so a flipped default survived. Both suites were hardened from 80% to 100%. See [`evidence/FAILURES_AND_FIXES.md`](evidence/FAILURES_AND_FIXES.md) (`FF-08`).

---

## Anatomy of a generated task

Every folder under `tasks/` is a standalone Harbor `0.25.0` task:

```text
tasks/duration-param-type/
├── instruction.md          # The spec the evaluated agent reads (no solution hints)
├── task.toml               # schema_version = "1.4", [metadata] base_commit, axis, license
├── environment/
│   └── Dockerfile          # python:3.12-slim + git + less, clones click @ base_commit
├── solution/
│   ├── patch.diff          # Reference solution as a genuine git diff
│   └── solve.sh            # Applies patch.diff with git apply (oracle agent)
└── tests/
    ├── test.sh             # Verifier entrypoint
    ├── grade.py            # Writes scalar reward to /logs/verifier/reward.txt
    ├── test_duration_param_type.py   # Generated feature tests
    ├── fail_to_pass.json   # Feature test node IDs (must go RED -> GREEN)
    └── pass_to_pass.json   # Click regression tests (must stay GREEN)
```

```mermaid
flowchart LR
    subgraph HOST["Host machine"]
        H["harbor run -p tasks/slug -a nop | oracle -e docker"]
    end
    subgraph CONTAINER["Linux container (python:3.12-slim)"]
        REPO["/repo = pallets/click @ base_commit"]
        SOLVE["solution/solve.sh<br/>(oracle only)"]
        TEST["tests/test.sh → grade.py"]
        REWARD[("/logs/verifier/reward.txt")]
    end
    H --> REPO
    H --> SOLVE --> REPO
    H --> TEST
    REPO --> TEST --> REWARD
    REWARD --> RESULT["result.json<br/>nop = 0.0 · oracle = 1.0"]
```

---

## End-to-end setup

Full OS-specific guide with troubleshooting: [`documentation/user-guides/SETUP.md`](documentation/user-guides/SETUP.md).

### Step 1 — Prerequisites

| Tool | Version | Check |
|------|---------|-------|
| Python | 3.12 or newer (Harbor 0.25.0 requires it) | `python --version` |
| Docker | Engine running, Linux containers | `docker info` |
| Git | 2.35 or newer (worktree support) | `git --version` |
| Node.js | 20 or newer (optional, governance checks only) | `node --version` |

### Step 2 — Clone and install

```bash
git clone https://github.com/Sadhu2005/TaskForge-AI.git
cd TaskForge-AI

python3.12 -m venv .venv
source .venv/bin/activate            # Windows PowerShell: .\.venv\Scripts\Activate.ps1

pip install -r requirements.txt      # includes harbor==0.25.0
pip install -e . --no-deps           # installs the `taskforge` command

harbor --version && taskforge --help
```

### Step 3 — Reproduce all 5 tasks offline (no API key needed)

```bash
export TASKFORGE_CACHE_DIR="evidence/replay_cache"    # PowerShell: $env:TASKFORGE_CACHE_DIR = "evidence/replay_cache"

taskforge --replay ingest                         # clone click @ cf19179e, index AST, run baseline
taskforge --replay ideate                         # 5 orthogonal proposals + diversity gate
taskforge --replay generate                       # spec → worktree patch → RED/GREEN tests → package
taskforge --replay validate --stability-runs 3    # Gates 1-5 in Docker (about 1 minute per task)
taskforge --replay report                         # VALIDATION_REPORT.md, metrics.json, MODELS_AND_TOOLS.md
```

Or run everything in one command: `taskforge --replay run-all`.

### Step 4 — (Optional) Run live with your own LLM

```bash
export TASKFORGE_LLM_PROVIDER="openai"    # openai | openrouter | gemini | anthropic | ollama
export OPENAI_API_KEY="sk-..."
export TASKFORGE_LLM_MODEL="gpt-4o-mini"
taskforge run-all
```

Local, keyless alternative: `TASKFORGE_LLM_PROVIDER=ollama TASKFORGE_LLM_MODEL=qwen2.5-coder:14b taskforge run-all`.

### Step 5 — Validate any task directly with Harbor

```bash
harbor run -p tasks/duration-param-type -a nop    -e docker -k 1 -o outputs/harbor_check --no-delete -y   # expect 0.0
harbor run -p tasks/duration-param-type -a oracle -e docker -k 3 -o outputs/harbor_check --no-delete -y   # expect 1.0
```

### Step 6 — Run the test suite and governance checks

```bash
pytest testing/ -m "not docker" -v    # 56 fast offline tests across 6 tiers
pytest testing/e2e/ -m docker -v      # live Docker + Harbor end-to-end test
npm run check:governance              # 600-line limit, LF endings, workboard integrity
npm run test:governance               # 11 governance tests
```

### Configuration reference

| Variable | Default | Purpose |
|----------|---------|---------|
| `TASKFORGE_LLM_PROVIDER` | `openai` | LLM backend |
| `TASKFORGE_LLM_MODEL` | provider default | Model ID |
| `TASKFORGE_LLM_API_KEY` | provider key variable | API key (never committed) |
| `TASKFORGE_LLM_BASE_URL` | provider default | Custom OpenAI-compatible endpoint |
| `TASKFORGE_CACHE_DIR` | `cache/llm` | Replay cache location |
| `TASKFORGE_STABILITY_RUNS` | `3` | Oracle trials per task (Gate 4) |
| `TASKFORGE_MUTATION_THRESHOLD` | `0.80` | Minimum kill rate (Gate 5) |
| `TASKFORGE_MAX_REPAIR_ATTEMPTS` | `3` | Self-healing synthesis attempts |

---

## CI/CD pipeline

Every push runs 7 independent test jobs in parallel. A final gate job runs only when all 7 pass, then enforces the 600-line file limit and publishes a summary. A separate governance workflow validates the workboard, line endings, and file sizes.

```mermaid
flowchart LR
    PUSH(["git push / pull request"]) --> U["1. Unit"]
    PUSH --> BU["2. Backend Unit"]
    PUSH --> IN["3. Integration"]
    PUSH --> FN["4. Functional"]
    PUSH --> RG["5. Regression"]
    PUSH --> E2E["6. E2E Offline"]
    PUSH --> DK["7. Docker E2E<br/>Harbor 0.25.0"]
    U --> GATE{{"All Tests Passed<br/>N:1 Gate"}}
    BU --> GATE
    IN --> GATE
    FN --> GATE
    RG --> GATE
    E2E --> GATE
    DK --> GATE
    GATE --> SUM["600-line check<br/>+ job summary"]
    PUSH --> GOV["Governance Enforcement<br/>workboard · LF · node tests"]
```

Workflow definitions: [`.github/workflows/ci.yml`](.github/workflows/ci.yml), [`.github/workflows/governance.yml`](.github/workflows/governance.yml), shared setup in [`.github/actions/setup-python-env/action.yml`](.github/actions/setup-python-env/action.yml).

---

## Why this solution is feasible

### Technical feasibility — proven, not projected

| Concern | Evidence it works |
|---------|-------------------|
| Does the target repo build and pass at the chosen commit? | Click `8.5.1` passes **2,434 / 2,434** tests in `python:3.12-slim` with `--network none` |
| Do tasks run in Harbor 0.25.0? | **20 real Docker Harbor runs** completed: 5 `nop` + 15 `oracle`, zero exceptions |
| Are tasks deterministic? | 3 oracle runs per task all scored `1.0`; offline replay regenerates 50/50 files byte-identically |
| Are tests meaningful? | 25/25 injected logic bugs were caught |
| Does it reproduce on a fresh machine? | Clean-room clone passed all tests; GitHub Actions passes all 8 CI jobs on Ubuntu |

### Cost and runtime

| Item | Measured value |
|------|----------------|
| Baseline Click test run | about 3.6 s (1,222 curated tests) |
| Harbor `nop` run per task | about 23–25 s |
| Harbor `oracle` run per task (3 trials) | about 29–32 s |
| Mutation testing per task | about 5 s (5 mutants at about 1 s each) |
| Full 5-task validation | about 8 minutes on a laptop with Docker Desktop |
| LLM usage for all 5 tasks | 45 replay calls (16 unique cached prompts in `evidence/replay_cache/`, `cursor-agent-replay` provenance, ~166k estimated tokens); **zero** live API cost in replay mode |

### Operational feasibility

- **No vendor lock-in:** any OpenAI-compatible endpoint works, including a local Ollama model with no cloud key.
- **No secrets in the repo:** keys come only from environment variables; the pre-ship secret scan of tracked files found none.
- **Small, reviewable code:** the largest code file is 350 lines; CI rejects anything over 600.
- **Extensible:** adding `colinhacks/zod` or `open-source-parsers/jsoncpp` means implementing one `RepoAdapter` subclass — the stubs and interface already exist.
- **Failure-aware:** 9 real failures hit during development (Python version, missing `less` binary, Harbor schema drift, CRLF, flag aliasing, surviving mutants, live synthesis file truncation, and more) are documented with root cause and fix in [`evidence/FAILURES_AND_FIXES.md`](evidence/FAILURES_AND_FIXES.md).

### Known limits

- Live Docker validation needs a running Docker engine; the offline suites run without it.
- Only the Click adapter is fully implemented; the `zod` and `jsoncpp` adapters are documented stubs.
- The committed replay cache reproduces this exact run; new ideas require a live LLM provider.

---

## Deliverables index (D1–D5)

| Deliverable | Location |
|-------------|----------|
| **D1 — Runnable source code** | [`backend/`](backend/), [`TEMPLATES/`](TEMPLATES/), [`SETUP.md`](documentation/user-guides/SETUP.md) |
| **D2 — Sample outputs** | [`tasks/`](tasks/) — 5 Harbor 0.25.0 packages pinned to `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` |
| **D3 — Validation evidence** | [`evidence/VALIDATION_REPORT.md`](evidence/VALIDATION_REPORT.md), [`evidence/harbor_logs/`](evidence/harbor_logs/), [`evidence/metrics.json`](evidence/metrics.json), [`evidence/FAILURES_AND_FIXES.md`](evidence/FAILURES_AND_FIXES.md), [`evidence/diversity_audit.json`](evidence/diversity_audit.json) |
| **D4 — Technical explanation** | [`documentation/TECHNICAL_EXPLANATION.md`](documentation/TECHNICAL_EXPLANATION.md), [`documentation/MODELS_AND_TOOLS.md`](documentation/MODELS_AND_TOOLS.md) |
| **D5 — Walkthrough demo** | Script and QA checklist: [`documentation/user-guides/DEMO_SCRIPT.md`](documentation/user-guides/DEMO_SCRIPT.md) |

---

## Repository structure

```text
TaskForge-AI/
├── backend/
│   ├── cli.py                  # `taskforge` command
│   ├── core/                   # 16 pipeline modules (ingest → evidence)
│   │   └── adapters/           # RepoAdapter interface + Click, Zod, JsonCpp adapters
│   └── services/               # LLM client + SHA-256 replay cache
├── TEMPLATES/                  # Harbor 0.25.0 task templates (LF)
├── tasks/                      # 5 generated, verified task packages
├── evidence/                   # Validation report, Harbor logs, metrics, replay cache, failures ledger
├── testing/                    # unit · backend-unit · integration · functional · regression · e2e · test-data
├── documentation/              # Setup, technical explanation, models/tools, architecture, demo script
├── scripts/governance/         # Workboard CLI + governance validator
├── tests/governance/           # Node.js governance tests
└── .github/                    # CI (7→1 N:1 gate), governance workflow, shared setup action
```

---

## License

TaskForge-AI pipeline code is provided for the Innodata AI Hackathon. Generated tasks build on [`pallets/click`](https://github.com/pallets/click), licensed under `BSD-3-Clause`.
