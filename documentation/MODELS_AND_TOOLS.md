# Models, Agents, Frameworks & Tools Disclosure (R14 Compliance)

In accordance with **Requirement R14**, every LLM model, coding agent, agent skill, evaluation framework, and CLI/runtime tool used to build and run **TaskForge-AI** is explicitly declared below.

---

## 1. Pipeline LLM Usage Ledger (Auto-Compiled from Telemetry)

| Provider / Provenance | Model / Cache-Key Slot | Total Calls | Cache Hits | Prompt Tokens | Completion Tokens | Execution Mode |
|-----------------------|------------------------|-------------|------------|---------------|-------------------|----------------|
| `cursor-agent-replay` | `gpt-4o-mini` | 45 | 45 | 119,842 | 45,941 | Deterministic SHA-256 Replay Cache (`evidence/replay_cache/`; Cursor IDE Agent artifacts keyed under default model slot) |

> **Replay Cache Provenance & Transparency Note:** Every artifact committed under `evidence/replay_cache/` (16 unique prompt-keyed JSON entries; `43,045` unique prompt tokens / `16,621` unique completion tokens, replayed across 45 total calls over ideation, spec generation, solution synthesis, test generation, and verification sweeps) carries `"provider": "cursor-agent-replay"`. These cached responses were generated during development by the **Cursor IDE Agent** and stored under the default cache-key model slot (`gpt-4o-mini`) so `taskforge --replay` reproduces all 5 task packages offline with **zero API keys and zero live paid OpenAI API calls**. Token counts above are the estimated counts recorded inside each cache entry. Live API execution against any OpenAI-compatible backend in Section 2 is supported out of the box via environment variables (`TASKFORGE_LLM_PROVIDER`, `TASKFORGE_LLM_API_KEY`, `TASKFORGE_LLM_MODEL`, `TASKFORGE_LLM_BASE_URL`).

---

## 2. Supported Provider-Agnostic Live LLM Backends (`backend/services/llm_client.py`)

| Provider Key | Default Base URL | API Key Env Var | Default Model ID |
|--------------|------------------|-----------------|------------------|
| `openai` | OpenAI default | `OPENAI_API_KEY` | `gpt-4o-mini` |
| `openrouter` | `https://openrouter.ai/api/v1` | `OPENROUTER_API_KEY` | `openai/gpt-4o-mini` |
| `gemini` | `https://generativelanguage.googleapis.com/v1beta/openai/` | `GEMINI_API_KEY` | `gemini-2.5-flash` |
| `anthropic` | `https://api.anthropic.com/v1/` | `ANTHROPIC_API_KEY` | `claude-sonnet-4-5` |
| `ollama` | `http://localhost:11434/v1` | *(none required)* | `qwen2.5-coder:14b` |

---

## 3. Coding Agents & Workspace Governance Skills

| Category | Name / Identifier | Role & Scope |
|----------|-------------------|--------------|
| Primary Coding Agent | Cursor IDE Agent | Architecture planning, RED→GREEN TDD pipeline engineering, deterministic replay-cache authoring (`cursor-agent-replay`), Harbor `0.25.0` verification, and documentation under mandatory workboard governance |
| Governance Enforcement | TaskForge Workboard & Cursor Hooks | `.cursor/hooks/agent-workboard.mjs`, `scripts/governance/workboard.mjs`, `scripts/governance/validate-agent-governance.mjs` (claim-before-edit, `<600`-line limit, strict LF check, branch rules) |
| Integrated Agent Skill | `ponytail` (`.agent-skills/ponytail/`) | YAGNI mindset, CLI-first pruning, minimal modular architecture |
| Integrated Agent Skill | `superpowers` (`.agent-skills/superpowers/`) | Strict RED→GREEN→REFACTOR TDD discipline |
| Integrated Agent Skill | `addyosmani-agent-skills` (`.agent-skills/addyosmani-agent-skills/`) | 6-stage SDLC lifecycle (`DEFINE → PLAN → BUILD → VERIFY → REVIEW → SHIP`) |
| Integrated Agent Skill | `ui-ux-pro-max` (`.agent-skills/ui-ux-pro-max/`) | Available vendor skill (unused in CLI-first Track 1 pipeline) |

---

## 4. Frameworks, Runtimes & CLI Tools

| Category | Tool / Package | Pinned Version | Role |
|----------|----------------|----------------|------|
| Evaluation Harness | `harbor` | `0.25.0` | Standardized Docker task container build, `nop` baseline pass, `oracle` solution pass, `result.json` reward aggregation |
| Container Runtime | Docker Desktop (Linux engine) | `29.9.3` | Isolated Linux container execution (`python:3.12-slim` base images) |
| Host Language Runtime | Python | `3.12.10` | Pipeline execution (`.venv`) and Harbor CLI host runtime (`>= 3.12`) |
| Task Container Runtime | Python (`python:3.12-slim`) | `3.12` | Clean isolated container executing `pallets/click@8.5.1` tests |
| Target Repository | `pallets/click` | `8.5.1` (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`) | BSD-3-Clause compulsory Track 1 target repository |
| Host Test Framework | `pytest` | `9.2.0` | 6-tier pipeline test pyramid (`unit`, `backend-unit`, `integration`, `functional`, `regression`, `e2e`) + Docker E2E |
| Container Test Framework | `pytest` | `8.4.1` | In-container Click regression (`pass_to_pass`) & feature (`fail_to_pass`) verification |
| Schema & Models | `pydantic` | `2.14.4` | Domain models (`backend/core/models.py`) and Harbor `TaskConfig` schema validation |
| LLM SDK | `openai` | `3.65.0` | OpenAI-compatible structured JSON client (`backend/services/llm_client.py`) |
| Environment Config | `python-dotenv` | `1.2.4` | Optional `.env` loading (never committed) |
| HTTP Utility | `requests` | `2.34.2` | Auxiliary HTTP client dependency (`requirements.txt`) |
| Version Control | Git | `2.x` | Clean commit checkout, isolated `git worktree` synthesis, unified `git diff`, `git apply --check` |
| Governance Runtime | Node.js | `22.18.0` | Governance CLI, validator, and `node:test` suite (`11/11` passing) |
