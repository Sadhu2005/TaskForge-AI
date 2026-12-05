# Innodata AI Hackathon — Project Master Plan

> **Track:** Track 1 — Coding Task Factory
> **Compulsory repository list:** `pallets/click`, `colinhacks/zod`, `open-source-parsers/jsoncpp`
> **Selected primary repository:** `pallets/click` (with pluggable `RepoAdapter` architecture)
> **Framework:** Harbor `== 0.25.*` (verified `0.25.0`, Python >= 3.12)
> **Status:** Active Execution (6-Stage SDLC)

---

## 1. Executive Summary

The Innodata AI Hackathon (Track 1) requires an **automated Coding Task Factory pipeline** that:

1. Clones one of the three compulsory public repositories at a chosen **real, recent, stable starting commit** (release tag ideal).
2. Automatically produces **5 distinct, substantively different feature-development task packages** from that single repository.
3. Packages each task per the verified **Harbor 0.25.0** task package specification (`instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solve.sh` + `solution/patch.diff`, `tests/test.sh` + `tests/grade.py` + `fail_to_pass.json` + `pass_to_pass.json`).
4. Validates every task through **5 adversarial verification gates**, including Harbor's two-pass matrix (**Baseline `nop`** → reward `0.0`, **Oracle `oracle`** → reward `1.0`), full regression preservation, multi-run stability, and diff-scoped AST mutation testing (`>= 80%`, target `100%` kill rate).
5. Delivers runnable CLI source code, 5 commit-tagged task packages, archived validation & mutation evidence, technical explanation with model/tool declarations, and a walkthrough demo video.

**Key constraint:** Arbitrary repositories, and target repos built in Django, Flask, FastAPI, React, Java, or Kotlin are **not permitted**. We strictly target `pallets/click` from the compulsory list.

---

## 2. Requirements Breakdown (R1–R14)

| # | Requirement | Detail |
|---|-------------|--------|
| R1 | Track selection | Track 1: Coding Task Factory (automated pipeline, not hand-crafted tasks) |
| R2 | Repository | Exactly one of: `pallets/click` (Python/pytest), `colinhacks/zod` (TS/pnpm+vitest), `open-source-parsers/jsoncpp` (C++/CMake+ctest) |
| R3 | Starting commit | Real, recent, stable commit (release tag ideal); repo must build + pass existing tests at this commit; full 40-char hash recorded in `task.toml` `[metadata].base_commit` |
| R4 | Pipeline language | CLI-first Python 3.12 pipeline; generated tasks execute using the target repo's own language, deps, and test runner |
| R5 | Task count & variation | 5 distinct, substantively different tasks across 5 orthogonal variation axes — not mere rewording/renaming |
| R6 | Task origin | Every task starts from a clean real commit where all existing tests pass; bug-fix tasks out of scope |
| R7 | Feature novelty | Generated features must **not exist upstream** at `base_commit` (and no PR-reversal shortcuts) |
| R8 | Framework | Harbor `== 0.25.*` (`pip install "harbor==0.25.*"`, requires Python >= 3.12) |
| R9 | Infrastructure | Docker running; Harbor CLI `0.25.x` on PATH; Git installed; LLM API keys in env vars (provider-agnostic OpenAI-compatible + deterministic replay cache) |
| R10 | Task package | Harbor 0.25.0 components: `instruction.md`, `task.toml`, `environment/Dockerfile`, `solution/solve.sh` (+ `patch.diff`), `tests/test.sh` (+ `grade.py`, `fail_to_pass.json`, `pass_to_pass.json`, feature tests) |
| R11 | Validation matrix | `nop` → `0.0`; `oracle` → `1.0`; any `pass_to_pass` failure → `0.0`; all `fail_to_pass` pass → `1.0`; `null` = environmental crash |
| R12 | Deliverables | D1 Runnable Source Code, D2 Sample Outputs, D3 Validation Evidence, D4 Technical Explanation, D5 Walkthrough Demo |
| R13 | Security scope | Standard feature development only; out of scope: exploits/vulnerabilities, malicious code, tests needing external network or real credentials |
| R14 | Declarations | Every model, agent, and tool used must be declared in `documentation/MODELS_AND_TOOLS.md` and Technical Explanation |

---

## 3. High-Level Closed-Loop Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│  TASKFORGE-AI CLOSED-LOOP CODING TASK FACTORY (CLI-FIRST PYTHON 3.12)   │
├─────────────────────────────────────────────────────────────────────────┤
│  1. REPO INGEST & AST ARCHAEOLOGY (ClickPythonAdapter)                  │
│     - Clean clone & checkout at locked 40-char base_commit              │
│     - Verify 100% baseline pytest pass + collect pass_to_pass node IDs  │
│     - AST-index public modules/classes/functions + upstream novelty map │
│                                                                         │
│  2. ORTHOGONAL 5-AXIS IDEATION & DIVERSITY GATE                         │
│     - Provider-agnostic OpenAI-compatible LLM + SHA-256 disk cache      │
│     - 5 distinct library axes + pairwise diversity & novelty guard      │
│                                                                         │
│  3. SPEC-FIRST GENERATION & ANTI-LEAKAGE LINTER                         │
│     - Generate unambiguous instruction.md first                         │
│     - Enforce required sections, zero solution hints, zero network/auth │
│                                                                         │
│  4. ISOLATED GIT-WORKTREE SYNTHESIS & SELF-HEALING LOOP                 │
│     - Apply edits inside isolated git worktree at base_commit           │
│     - Run pytest with bounded repair loop (<= 3 attempts)               │
│     - Extract genuine `git diff` -> solution/patch.diff + solve.sh      │
│                                                                         │
│  5. SPEC-DRIVEN ADVERSARIAL TEST SYNTHESIS                              │
│     - Generate hidden pytest suite from instruction.md contract         │
│     - Verify RED on pristine worktree, GREEN with patch applied         │
│     - Assemble Harbor 0.25.0 package (strict LF line endings)           │
│                                                                         │
│  6. 5-GATE ADVERSARIAL VERIFICATION ENGINE                              │
│     - Gate 1: Schema, LF check, git apply --check, harbor tasks check   │
│     - Gate 2: RED Gate (`harbor run -a nop` == 0.0)                     │
│     - Gate 3: GREEN + Regression (`harbor run -a oracle` == 1.0)        │
│     - Gate 4: Stability Gate (3x repeated runs, 0% flakiness)           │
│     - Gate 5: Diff-Scoped AST Mutation Gate (>= 80%, target 100% kill)  │
│                                                                         │
│  7. EVIDENCE & R14 DECLARATION COMPILER                                 │
│     - Emit evidence/VALIDATION_REPORT.md + documentation/MODELS_AND_TOOLS.md │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 4. Six-Stage SDLC Execution Plan

| Stage | Goal | Key Activities | Exit Criteria |
|-------|------|----------------|---------------|
| **Stage 1: DEFINE** | Governance, Env & Hygiene | Python 3.12 `.venv`, `harbor==0.25.0`, Docker verified; repair hooks, workboard, tests, CI, docs, LF `.gitattributes`; trim unused web stubs | All governance & CI checks pass; env verified |
| **Stage 2: PLAN** | Harbor 0.25.0 Contract & Pilot | Capture `harbor tasks schema`/`init`; lock `pallets/click` release tag & `base_commit`; rewrite `TEMPLATES/`; pass 1 pilot task (`nop=0.0`, `oracle=1.0`) | Verified templates & 1 passing Docker pilot task |
| **Stage 3: BUILD** | Automated Factory Core (TDD) | Build modular `<600`-line pipeline (`adapters`, `repo_ingest`, `ideator`, `worktree_manager`, `synthesizer`, `test_generator`, `package_builder`, `harbor_validator`, `mutation_tester`, `cli`) | Full pytest pyramid passes 100% |
| **Stage 4: VERIFY** | 5 Tasks + 5-Gate Validation | Generate 5 orthogonal `pallets/click` tasks (+ backup); pass Gates 1–5 (`nop=0.0`, `oracle=1.0`, stability, AST mutation kills >= 80%) | 5 validated task packages + replay check |
| **Stage 5: REVIEW** | Deliverables D1–D5 | `README.md`, `SETUP.md`, `VALIDATION_REPORT.md`, `FAILURES_AND_FIXES.md`, `MODELS_AND_TOOLS.md`, `TECHNICAL_EXPLANATION.md`, demo video | All 5 deliverables complete & QA'd |
| **Stage 6: SHIP** | Pre-Mortem Audit & Release | Clean-room clone test, Edge-Case A–F check, R1–R14 audit, workboard resolution, PR merge to `main`, tag `v1.0.0-submission` | Submission-ready ahead of Dec 13 |

---

## 5. Repository Selection Analysis (Compulsory List)

| Repository | Language | Domain | Test Runner | Build Complexity | Verdict |
|------------|----------|--------|-------------|------------------|---------|
| **`pallets/click`** | Python | CLI library | pytest | Low (`pip install -e .`) | **Primary Selection** — fastest Docker/pytest iteration, rich library feature surface, native Python fit |
| `colinhacks/zod` | TS/JS | Schema validation | vitest | Medium (Node + pnpm + build) | Extension adapter stub (`ZodAdapter`) |
| `open-source-parsers/jsoncpp` | C++ | JSON library | CMake + ctest | High (compiler + CMake) | Extension adapter stub (`JsonCppAdapter`) |

---

## 6. 360° Edge Cases & Mitigations (Summary)

Full 360° catalog lives in `documentation/agent-governance/EDGE_CASES.md`. Critical mitigations built directly into the pipeline:
- **Python 3.12 requirement for Harbor 0.25.0:** Dedicated `.venv` on Python 3.12; task Dockerfiles use `python:3.12-slim` and never install `harbor` inside the task image.
- **Windows CRLF container crash:** `.gitattributes` + `fs_utils.py` LF-only writer + governance validator CRLF gate.
- **Hallucinated unified diffs:** Isolated `git worktree` edits + real `git diff` + `git apply --check`.
- **Weak/tautological tests:** Spec-driven test synthesis + RED baseline gate + AST mutation kill gate (`>= 80%`).
- **LLM API rate limits / reproducibility:** SHA-256 disk cache + `--replay` offline mode + automatic R14 telemetry logging.

---

## 7. Risk Register (Top 10)

| Rank | Risk | Probability | Impact | Mitigation |
|------|------|-------------|--------|------------|
| 1 | Docker/Harbor env mismatch in judge env | Medium | High | Pin `harbor==0.25.*`, `python:3.12-slim`, test in clean container |
| 2 | Oracle reward < 1.0 due to patch/test drift | Medium | High | Real `git worktree` `git diff` + `git apply --check` + full baseline regression pass |
| 3 | Windows CRLF breaks Linux container scripts | High | High | LF enforced in `.gitattributes`, `fs_utils.py`, and governance validator |
| 4 | Task variation deemed superficial | Low | High | 5 orthogonal library axes + automated `diversity_gate.py` pairwise scoring |
| 5 | Flaky feature tests | Low | Medium | 3x container stability gate; no timing/network dependencies |
| 6 | Weak feature tests fail mutation review | Medium | High | Automated AST mutation gate (`>= 80%`, target `100%` kill) + test hardening loop |
| 7 | Model API limits or cost spikes | Medium | Medium | Provider-agnostic OpenAI-compatible client + SHA-256 disk replay cache |
| 8 | Scope creep (UI/auth web app) misses deadline | High | High | Strict CLI-first YAGNI (`ponytail`) — zero unused web/auth stubs |
| 9 | Missing validation evidence or R14 declarations | Low | High | Automated `evidence_compiler.py` emitting D3 report & `MODELS_AND_TOOLS.md` |
| 10 | Demo video / deadline slip | Low | High | Internal deadline Dec 13 (1 week buffer before Dec 20) |

---

## 8. Success Criteria (Alignment to Judging Criteria)

| Judging Criterion | Weight | How TaskForge-AI Satisfies |
|-------------------|--------|----------------------------|
| Implementation & Repeatability | High | Modular CLI pipeline, pluggable `RepoAdapter`, `--replay` cache, clean Docker/Harbor setup |
| Validity & Validation Evidence | High | 5-gate verification (`nop=0.0`, `oracle=1.0`, 0 Click regressions, 3x stability, AST mutation kill matrix, raw logs) |
| Task Quality & Novelty | Medium | 5 orthogonal additive library features on `pallets/click`, provably absent upstream, clear `instruction.md` |
| Technical Explanation | Medium | `TECHNICAL_EXPLANATION.md` + auto-generated `MODELS_AND_TOOLS.md` tracing R1–R14 |
| Walkthrough Demo | Medium | Concise end-to-end terminal demo showing ingest → ideation → synthesis → Harbor validation → mutation kills |

---

## 9. Immediate Execution Milestones

1. **Stage 1 (DEFINE):** Complete `.venv` (Python 3.12 + `harbor==0.25.0`), fix governance/CI/docs, trim unused stubs, merge to `main`.
2. **Stage 2 (PLAN):** Verify `harbor tasks schema`, lock `pallets/click` `base_commit`, rewrite `TEMPLATES/`, pass 1 pilot task (`nop=0.0`, `oracle=1.0`).
3. **Stage 3 (BUILD):** Build modular CLI pipeline via strict RED→GREEN→REFACTOR TDD (`testing/` 100% green).
4. **Stage 4 (VERIFY):** Generate & 5-gate validate all 5 `pallets/click` task packages.
5. **Stage 5–6 (REVIEW & SHIP):** Compile D1–D5 deliverables, record walkthrough demo, run clean-clone audit, tag `v1.0.0-submission`.

---

## 10. Document Index

| Document | Purpose |
|----------|---------|
| `documentation/architecture/PLAN.md` | Master architectural and SDLC plan |
| `documentation/architecture/RESEARCH.md` | Harbor `0.25.0` and compulsory repository research |
| `documentation/architecture/REPO_ANALYSIS.md` | Repository selection matrix and locked `base_commit` |
| `documentation/architecture/TASK_SPEC.md` | Harbor `0.25.0` package contract and 5 orthogonal Click variation axes |
| `documentation/harbor/HARBOR_VALIDATION.md` | Harbor validation commands, reward math, and troubleshooting |
| `documentation/agent-governance/EDGE_CASES.md` | Consolidated 360° edge-case catalog and mitigations |
| `documentation/user-guides/DELIVERABLES.md` | D1–D5 checklist and judging criteria alignment |
| `documentation/user-guides/TIMELINE.md` | Milestones and Dec 13 / Dec 20 schedule |
| `documentation/user-guides/SETUP.md` | Clean environment setup & reproduction instructions |
| `TEMPLATES/*` | Verified Harbor `0.25.0` task package templates |
