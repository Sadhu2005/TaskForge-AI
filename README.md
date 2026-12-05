# TaskForge-AI — Automated Coding Task Factory (Track 1)

**TaskForge-AI** is an automated, closed-loop **Coding Task Factory** built for the **Innodata AI Hackathon (Track 1)**. Given a locked upstream Git repository commit, it autonomously maps the codebase via AST, ideates **5 substantively different additive feature tasks** across 5 orthogonal engineering axes, synthesizes and verifies reference patches inside isolated Git worktrees, generates spec-driven adversarial tests, packages Harbor `0.25.0` Docker benchmarks, and validates every task through a **5-Gate Quality Matrix** (`nop == 0.0`, `oracle == 1.0`, `k=3` stability, and `>= 80%` diff-scoped Python AST mutation kill rate).

---

## Headline Verification Results (`pallets/click@8.5.1`)

- **Target Repository:** [`pallets/click`](https://github.com/pallets/click) release **`8.5.1`** (`BSD-3-Clause`)
- **Locked `base_commit`:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Harbor Version:** `harbor==0.25.0` (`schema_version = "1.4"`, Linux Docker containers)
- **Overall Verdict:** **5 / 5 Tasks PASS** | **5 / 5 `nop = 0.0`** | **15 / 15 `oracle = 1.0` (`3x` stability)** | **25 / 25 (100.0%) AST Mutants Killed** | **0 Click Regressions** (`1,222` curated baseline tests)

| # | Task Package | Variation Axis | Target Modules | `nop` | `oracle` (`k=3`) | AST Mutation Kill |
|---|---|---|---|---|---|---|
| 1 | [`tasks/duration-param-type`](tasks/duration-param-type/) | Axis 1 — Parameter Type & Parsing | `src/click/types.py`, `src/click/__init__.py` | `0.0` (23.4s) | `1.0` (3/3, 29.3s) | **100% (5/5)** |
| 2 | [`tasks/option-constraint-rules`](tasks/option-constraint-rules/) | Axis 2 — Declarative Option Constraints | `src/click/core.py` | `0.0` (24.8s) | `1.0` (3/3, 31.1s) | **100% (5/5)** |
| 3 | [`tasks/group-command-aliases`](tasks/group-command-aliases/) | Axis 3 — Dispatch & Lifecycle | `src/click/core.py` | `0.0` (25.2s) | `1.0` (3/3, 32.0s) | **100% (5/5)** |
| 4 | [`tasks/command-json-schema-export`](tasks/command-json-schema-export/) | Axis 4 — Introspection & Formatting | `src/click/formatting.py`, `src/click/core.py`, `src/click/__init__.py` | `0.0` (24.7s) | `1.0` (3/3, 32.4s) | **100% (5/5)** |
| 5 | [`tasks/context-parameter-provenance`](tasks/context-parameter-provenance/) | Axis 5 — Context & Error Diagnostics | `src/click/core.py`, `src/click/exceptions.py` | `0.0` (25.0s) | `1.0` (3/3, 31.1s) | **100% (5/5)** |

---

## Pipeline Architecture

```
pallets/click @ cf19179e (8.5.1)
        │
        ▼
[Stage 1: Repo Ingest + AST Mapper] ──► 380 public symbols, 1,222 baseline tests verified
        │
        ▼
[Stage 2: 5-Axis Feature Ideation]  ──► Diversity Gate + Upstream Novelty + Anti-Bugfix Filter
        │
        ▼
[Stage 3: Spec-First Generation]    ──► instruction.md + Anti-Leakage / Completeness Linter
        │
        ▼
[Stage 4: Worktree Solution Synth]  ──► Isolated git worktree -> bounded repair -> patch.diff
        │
        ▼
[Stage 5: Adversarial Test Gen]     ──► AST no-network check -> RED on base -> GREEN on patch
        │
        ▼
[Stage 6: Harbor 0.25.0 Packager]   ──► task.toml (1.4), Dockerfile, solve.sh, test.sh, grade.py (LF)
        │
        ▼
[Stage 7: 5-Gate Verification Loop] ──► Schema/LF -> nop=0.0 -> oracle=1.0 (k=3) -> AST Mutation (>=80%)
        │                                     └─ surviving mutant triggers automated test hardening
        ▼
[Stage 8: Evidence Compiler]        ──► VALIDATION_REPORT.md, metrics.json, MODELS_AND_TOOLS.md
```

---

## Quickstart

Full OS-verified prerequisites and live LLM instructions are in **[`documentation/user-guides/SETUP.md`](documentation/user-guides/SETUP.md)**.

### 1. Install (`Python >= 3.12`, Docker running, Git)

```bash
python3.12 -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e . --no-deps
```

### 2. Reproduce All 5 Tasks Offline (Zero API Keys Required)

```bash
# Linux/macOS: export TASKFORGE_CACHE_DIR="evidence/replay_cache"
# PowerShell:  $env:TASKFORGE_CACHE_DIR = "evidence/replay_cache"

taskforge --replay ingest
taskforge --replay ideate
taskforge --replay generate
taskforge --replay validate --stability-runs 3
taskforge --replay report
```

### 3. Validate Any Task Directly with Harbor 0.25.0

```bash
harbor run -p tasks/duration-param-type -a nop -e docker -k 1 --no-delete -y
harbor run -p tasks/duration-param-type -a oracle -e docker -k 3 --no-delete -y
```

### 4. Run Test Suite & Governance Checks

```bash
pytest testing/ -m "not docker" -v   # 50/50 fast 6-tier pipeline tests
pytest testing/e2e/ -m docker -v     # Live Docker Harbor E2E verification
npm run check:governance             # File size (<600 lines), LF scripts, workboard audit
npm run test:governance              # 11/11 governance unit & hook tests
```

---

## Deliverables Index (D1–D5)

| Deliverable | Location | Description |
|-------------|----------|-------------|
| **D1 — Runnable Source Code** | [`backend/`](backend/), [`TEMPLATES/`](TEMPLATES/), [`SETUP.md`](documentation/user-guides/SETUP.md) | Modular `<320`-line CLI pipeline, `RepoAdapter` abstraction, Harbor `0.25.0` templates, 51-test pytest suite |
| **D2 — Sample Outputs** | [`tasks/`](tasks/) | 5 complete, self-contained Harbor `0.25.0` task packages pinned to `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` |
| **D3 — Validation Evidence** | [`evidence/VALIDATION_REPORT.md`](evidence/VALIDATION_REPORT.md), [`evidence/FAILURES_AND_FIXES.md`](evidence/FAILURES_AND_FIXES.md), [`evidence/harbor_logs/`](evidence/harbor_logs/), [`evidence/metrics.json`](evidence/metrics.json) | Raw Harbor `nop`/`oracle` `result.json` & `grade_report.json` logs (20 Docker trials), AST mutation kill matrix (25/25), and real failure/fix ledger |
| **D4 — Technical Explanation** | [`documentation/TECHNICAL_EXPLANATION.md`](documentation/TECHNICAL_EXPLANATION.md), [`documentation/MODELS_AND_TOOLS.md`](documentation/MODELS_AND_TOOLS.md) | Architecture, `RepoAdapter` design, 5-axis diversity rubric, 5-gate verification, AST mutation methodology, R1–R14 traceability, and full model/tool disclosures |
| **D5 — Walkthrough Demo** | [`documentation/user-guides/DEMO_SCRIPT.md`](documentation/user-guides/DEMO_SCRIPT.md) | Timestamped end-to-end walkthrough demo script and recording QA checklist |

---

## Project Structure

```
TaskForge-AI/
├── backend/                    # Modular CLI-first Python pipeline (all files < 320 lines)
│   ├── cli.py                  # `taskforge` CLI (ingest, ideate, generate, validate, mutate, report, run-all)
│   ├── core/                   # AST mapper, diversity gate, worktree synthesizer, Harbor & AST mutation gates
│   │   └── adapters/           # RepoAdapter ABC + ClickPythonAdapter (+ Zod & JsonCpp stubs)
│   └── services/               # Provider-agnostic OpenAI-compatible LLM client + SHA-256 replay cache
├── TEMPLATES/                  # Verified Harbor 0.25.0 LF templates (schema_version = "1.4")
├── tasks/                      # 5 generated & 5-gate verified pallets/click@8.5.1 Harbor task packages
├── evidence/                   # Validation report, failures/fixes ledger, raw Harbor logs, metrics, replay cache
├── testing/                    # 6-tier pytest pyramid (unit, backend-unit, integration, functional, regression, e2e)
├── documentation/              # SETUP.md, TECHNICAL_EXPLANATION.md, MODELS_AND_TOOLS.md, DEMO_SCRIPT.md, architecture
├── scripts/governance/         # Workboard CLI & governance validator (<600-line, LF, branch enforcement)
└── tests/governance/           # Node.js governance unit & hook test suite
```
