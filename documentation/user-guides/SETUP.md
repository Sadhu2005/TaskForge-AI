# TaskForge-AI — Setup & Execution Guide

This guide provides OS-verified setup and execution steps for **TaskForge-AI** (Innodata AI Hackathon — Track 1: Automated Coding Task Factory). All commands below were verified on Windows 11 (PowerShell 5.1) with Docker Desktop (Linux engine) and are equally compatible with Linux and macOS (Bash/Zsh).

---

## 1. Prerequisites

| Tool | Required Version | Verification Command |
|------|------------------|----------------------|
| **Python** | `>= 3.12` (verified `3.12.10`) | `python --version` |
| **Docker** | Engine running (Linux containers) | `docker info` |
| **Harbor CLI** | `0.25.x` (pinned `0.25.0`) | `harbor --version` |
| **Git** | `>= 2.35` (supports `git worktree`) | `git --version` |
| **Node.js** | `>= 20` (optional; for governance validator & hook tests) | `node --version` |

> **Why Python >= 3.12?** Upstream `harbor==0.25.0` explicitly requires `Requires-Python >= 3.12`. Attempting to install `harbor==0.25.*` on Python 3.10 or 3.11 will fail dependency resolution.

---

## 2. Clone & Install

### Windows (PowerShell)

```powershell
git clone https://github.com/Sadhu2005/TaskForge-AI.git
cd TaskForge-AI

# Create Python 3.12 virtual environment
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1

# Install pinned dependencies and editable `taskforge` CLI
python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e . --no-deps

# Verify installations
python --version
harbor --version
taskforge --help
docker info
```

### Linux / macOS (Bash / Zsh)

```bash
git clone https://github.com/Sadhu2005/TaskForge-AI.git
cd TaskForge-AI

python3.12 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e . --no-deps

python --version
harbor --version
taskforge --help
docker info
```

---

## 3. Running Mode A — Deterministic Offline Replay (Zero API Keys Required)

TaskForge-AI ships with a tracked SHA-256 deterministic replay cache in `evidence/replay_cache/`. Evaluators and judges can reproduce **all 5 `pallets/click@8.5.1` task packages byte-for-byte** and run full Docker Harbor 0.25.0 validation without configuring any external LLM API key.

### Windows (PowerShell)

```powershell
$env:TASKFORGE_CACHE_DIR = "evidence/replay_cache"

# Step 1: Ingest pallets/click@8.5.1 (base_commit cf19179e8e2fd54c601378cec9e0d21bb12b6fb1)
taskforge --replay ingest

# Step 2: Ideate 5 orthogonal features (+1 backup) and run diversity & novelty gates
taskforge --replay ideate

# Step 3: Generate all 5 Harbor 0.25.0 task packages (spec -> worktree patch -> RED/GREEN tests -> package)
taskforge --replay generate

# Step 4: Run Harbor 0.25.0 Docker Gates 1-4 (nop=0.0, oracle=1.0, k=3 stability) + Gate 5 AST Mutation Testing
taskforge --replay validate --stability-runs 3

# Step 5: Compile D3 Validation Report, metrics.json, and R14 MODELS_AND_TOOLS.md
taskforge --replay report
```

Or run the entire closed-loop pipeline in a single command:

```powershell
$env:TASKFORGE_CACHE_DIR = "evidence/replay_cache"
taskforge --replay run-all
```

### Linux / macOS (Bash / Zsh)

```bash
export TASKFORGE_CACHE_DIR="evidence/replay_cache"
taskforge --replay run-all
```

---

## 4. Running Mode B — Live LLM Execution (Provider-Agnostic)

TaskForge-AI uses an OpenAI-compatible client (`backend/services/llm_client.py`) configured strictly via environment variables (never hardcoded keys).

| Environment Variable | Default | Description |
|----------------------|---------|-------------|
| `TASKFORGE_LLM_PROVIDER` | `openai` | `openai`, `openrouter`, `gemini`, `anthropic`, or `ollama` |
| `TASKFORGE_LLM_API_KEY` | *(falls back to provider key env var)* | API key (`OPENAI_API_KEY`, `OPENROUTER_API_KEY`, `GEMINI_API_KEY`, `ANTHROPIC_API_KEY`) |
| `TASKFORGE_LLM_MODEL` | provider default (`gpt-4o-mini`) | Model ID to invoke |
| `TASKFORGE_LLM_BASE_URL` | provider default | Optional custom OpenAI-compatible base URL |
| `TASKFORGE_CACHE_DIR` | `cache/llm` | Directory for SHA-256 disk response cache |
| `TASKFORGE_STABILITY_RUNS` | `3` | Number of `oracle` Harbor trials per task (Gate 4) |
| `TASKFORGE_MUTATION_THRESHOLD` | `0.80` | Minimum AST mutation kill rate (Gate 5) |
| `TASKFORGE_MAX_REPAIR_ATTEMPTS` | `3` | Bounded self-healing synthesis retries per task |

### Example: Live OpenAI Run

```bash
export TASKFORGE_LLM_PROVIDER="openai"
export OPENAI_API_KEY="sk-..."
export TASKFORGE_LLM_MODEL="gpt-4o-mini"
taskforge run-all
```

### Example: Local Ollama Run (No Cloud Key)

```bash
export TASKFORGE_LLM_PROVIDER="ollama"
export TASKFORGE_LLM_MODEL="qwen2.5-coder:14b"
taskforge run-all
```

---

## 5. Direct Harbor 0.25.0 Validation Commands

Each task under `tasks/` is a standalone Harbor `0.25.0` task package (`schema_version = "1.4"`). You can verify any task directly with the `harbor` CLI:

```bash
# Baseline nop pass (MUST emit reward = 0.0)
harbor run -p tasks/duration-param-type -a nop -e docker -k 1 -o outputs/harbor_check --no-delete -y

# Reference oracle pass (MUST emit reward = 1.0 across all k=3 trials)
harbor run -p tasks/duration-param-type -a oracle -e docker -k 3 -o outputs/harbor_check --no-delete -y
```

Repeat for all 5 generated tasks:
- `tasks/duration-param-type`
- `tasks/option-constraint-rules`
- `tasks/group-command-aliases`
- `tasks/command-json-schema-export`
- `tasks/context-parameter-provenance`

> **Harbor 0.25.0 Note:** `harbor tasks check` was removed in `0.25.0` (replaced by an LLM-backed `harbor check` command). Offline structural validation in TaskForge-AI Gate 1 instantiates `harbor.models.task.task.Task(task_dir)` directly via Pydantic alongside strict TOML key and LF line-ending checks.

---

## 6. Running the Test Suite & Governance Checks

```bash
# Full 6-tier Python test pyramid (56 fast offline tests: unit, backend-unit, integration, functional, regression, e2e)
pytest testing/ -m "not docker" -v

# Live Docker Harbor E2E verification test
pytest testing/e2e/ -m docker -v

# Governance validator (600-line limit, LF scripts, workboard integrity, branch rules) & governance tests
npm run check:governance
npm run test:governance
```

---

## 7. Troubleshooting

| Symptom | Cause | Fix |
|---------|-------|-----|
| `harbor` install fails with version error | Python `< 3.12` active | Recreate `.venv` using Python `3.12+` |
| `docker info` fails or `null` reward | Docker Desktop / daemon stopped | Start Docker Desktop (Linux containers mode) and retry |
| `/bin/bash^M: bad interpreter` inside container | CRLF line endings introduced on Windows | Run `git config core.autocrlf false` and re-checkout (`LF` is enforced by `.gitattributes` and `fs_utils.py`) |
| `test_echo_via_pager` fails in container | Missing `less` binary in minimal Python image | Already fixed in `TEMPLATES/Dockerfile.template` (`apt-get install -y less`) |
| `Cache miss in replay mode` | `TASKFORGE_CACHE_DIR` not pointing to tracked cache | Set `TASKFORGE_CACHE_DIR=evidence/replay_cache` |
