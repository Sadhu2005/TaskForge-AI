# Innodata AI Hackathon — 360° Edge Cases & Risk Mitigation

> **Purpose:** Consolidated edge-case pre-mortem across technical, task-quality, process, and compliance dimensions.
> **Use:** Review at the start of every SDLC stage; verify every mitigation before shipping.

---

## How to Use This Document

- Treat each edge case as a **pre-mortem**: assume it will occur and engineer deterministic guardrails.
- Review the relevant category at each SDLC gate.
- Update mitigations as verified during Stage 6 (`SHIP`).

---

## A. Technical / Infrastructure Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| T1 | Docker daemon not running / unavailable in judge environment | All Harbor runs fail (`null` reward) | Document Docker prerequisite; check `docker info` in preflight; pin Linux container base images |
| T2 | Harbor CLI version != `0.25.x` or host Python < `3.12` | `harbor==0.25.0` fails to install or behaves differently | Require Python `>= 3.12` in `.venv` & `SETUP.md`; pin `harbor==0.25.*`; verify `harbor --version` |
| T3 | `base_commit` repo does not build or existing tests fail | Invalid starting point; violates R3/R6 | Verify 100% `pytest` pass locally & inside clean Docker at release tag **before** generating tasks |
| T4 | Chosen commit too old / feature already exists upstream | Violates R7 (feature novelty) | Use recent stable release tag; run AST + git history upstream novelty guard |
| T5 | Reference solution patch fails to apply cleanly | Oracle run fails (`reward != 1.0`) | Synthesize inside isolated `git worktree`, extract genuine `git diff`, verify `git apply --check` |
| T6 | Regression tests (`pass_to_pass`) fail after oracle applied | Reward forced to `0.0` | Keep all features strictly additive; run full baseline Click suite in `oracle` pass |
| T7 | Feature tests flaky / non-deterministic | Inconsistent rewards | Run Gate 4 stability check (`k=3` runs); ban timing/random/network dependencies |
| T8 | Tests require external network or real credentials | Out of scope per security rule R13 | Static AST import linter banning network libraries + offline test execution |
| T9 | Feature introduces security vulnerability / exploit | Disqualification risk | Restrict ideation strictly to additive CLI library features; static review gate |
| T10 | Model API rate limits / missing keys | Pipeline stalls during run or judge reproduction | Provider-agnostic OpenAI-compatible client + SHA-256 disk replay cache (`--replay`) + env-var-only keys |
| T11 | Docker build timeout (esp. C++ jsoncpp) | Validation hangs or returns `null` | Primary target `pallets/click` (`python:3.12-slim`, seconds to build); optimize Dockerfile caching |
| T12 | Windows CRLF line endings break Linux container scripts | `solve.sh` / `test.sh` fail with `/bin/bash^M` (`null` reward) | Enforce LF in `.gitattributes`, `fs_utils.py`, and `validate-agent-governance.mjs` |
| T13 | `harbor` installed inside task Dockerfile or wrong `task.toml` schema | Container build fails or Pydantic rejects `task.toml` | Never install `harbor` in task Dockerfile; match exact `harbor==0.25.0` `TaskConfig` (`schema_version = "1.4"`, `[metadata]`) |

---

## B. Task Quality Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| Q1 | Tasks differ only by rewording/renaming | Violates R5 (variation strategy) | Enforce 5 orthogonal library axes + automated `diversity_gate.py` pairwise check |
| Q2 | `instruction.md` ambiguous, incomplete, or leaks solution | Evaluated agent fails or evaluation invalid | Spec-first generation + static anti-leakage/completeness linter + blind-read QA |
| Q3 | Task too trivial or overly broad | Weak benchmark signal | Target medium-complexity additive library capabilities touching clear behavioral invariants |
| Q4 | `solution/patch.diff` includes test files or unrelated edits | Contaminates oracle / breaks `git apply` | Strip non-`src/` changes in `solution_synthesizer.py`; keep tests exclusively in `tests/` |
| Q5 | `pass_to_pass` misses regressions | Validation matrix weak | Include verified baseline `pallets/click` pytest suite; any failure forces reward `0.0` |
| Q6 | `fail_to_pass` tests are tautological / miss bugs | Weak D3 validation evidence | Enforce Gate 2 RED (`nop == 0.0`) + Gate 5 AST Mutation Gate (`>= 80%`, target `100%` kill) |

---

## C. Process / Delivery Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| P1 | Scope creep (unused web/auth UI scaffolding) | Misses Dec 13 deadline with 0 tasks | CLI-first YAGNI (`ponytail`); trimmed unused React/FastAPI stubs |
| P2 | Walkthrough demo video fails / unreadable font | D5 deliverable weak | Script & record early in Stage 5; verify playback + backup copy |
| P3 | Technical explanation missing model/tool declarations | Violates R14 | Auto-generate `documentation/MODELS_AND_TOOLS.md` from pipeline telemetry |
| P4 | Submission deadline missed | Disqualification | Internal deadline Dec 13 (7 days before Dec 20 finalist presentation) |
| P5 | Judges run in different standardized Docker env | Reproducibility failure | Clean-clone verification from `SETUP.md` + deterministic `--replay` mode |

---

## D. Compliance Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| C1 | Using forbidden target repo (Django/Flask/FastAPI/React/Java/Kotlin) | Disqualified | Strictly target `pallets/click` from compulsory list |
| C2 | Bug-fix task or PR-reversal submitted instead of novel feature | Out of scope / violates R6–R7 | Anti-bugfix classifier + upstream novelty check; no PR reversal |
| C3 | Starting from modified repository | Violates R6 | Always clone clean upstream `base_commit`; reject dirty worktrees |
| C4 | Undeclared model/tool usage or committed API keys | Non-compliance / security breach | Env-var-only keys, `.gitignore` `.env`, auto-emitted R14 declarations |

---

## E. Top 10 Risk Register

| Rank | Risk | Probability | Impact | Key Mitigation |
|------|------|-------------|--------|----------------|
| 1 | Docker/Harbor environment failure in judge env | Medium | High | Pin `harbor==0.25.*` & `python:3.12-slim`; test in clean container |
| 2 | Oracle reward < 1.0 due to patch/test drift | Medium | High | Isolated `git worktree` `git diff` + `git apply --check` |
| 3 | Windows CRLF breaking container shell scripts | High | High | `.gitattributes` + `fs_utils.py` LF enforcement + validator gate |
| 4 | Superficial task variations | Low | High | 5 orthogonal axes + `diversity_gate.py` |
| 5 | Weak feature tests surviving mutation testing | Medium | High | Automated AST mutation gate (`>= 80%` kill) + test-hardening loop |
| 6 | Flaky feature tests | Low | Medium | 3x stability gate; deterministic mocks/fixtures only |
| 7 | Model API rate limits | Medium | Medium | Provider-agnostic client + SHA-256 disk replay cache |
| 8 | Scope drift delaying core tasks | High | High | Strict CLI-first YAGNI; core factory before any extras |
| 9 | Missing validation logs or R14 declarations | Low | High | Automated `evidence_compiler.py` |
| 10 | Demo video / deadline slip | Low | High | Dec 13 internal deadline + early recording |

---

## F. Edge-Case Review Cadence

| SDLC Stage | Focus Checklist | Status |
|------------|-----------------|--------|
| Stage 1–2 (DEFINE & PLAN) | T1, T2, T3, T12, T13, C1, C3, P1 | **VERIFIED** (`5b8ea1c`, `5cddd0a`) |
| Stage 3 (BUILD) | T5, T8, T10, T12, Q1–Q6, C2 | **VERIFIED** (`af3baec`, `50/50` pytest) |
| Stage 4 (VERIFY) | T4, T6, T7, T9, T11, Q6, D3 evidence | **VERIFIED** (`5/5 nop=0.0`, `15/15 oracle=1.0`, `25/25` AST mutation kills) |
| Stage 5 (REVIEW) | P2–P5, C4, D1–D5 completeness | **VERIFIED** (`SETUP.md`, `README.md`, `TECHNICAL_EXPLANATION.md`, `MODELS_AND_TOOLS.md`, `DEMO_SCRIPT.md`, clean-room clone PASS) |
| Stage 6 (SHIP) | Full A–E pre-mortem + secret/600-line/CI audit | **VERIFIED** (`0` secrets, `0` CRLF, `0` oversized files across `272` files; `51/51` pytest incl. Docker E2E; `11/11` governance tests) |

---

## G. Stage 6 Final Pre-Mortem Verification Sign-Off

| Section | Items Checked | Result | Evidence |
|---------|---------------|--------|----------|
| **A. Technical / Infrastructure** | `T1`–`T13` | **13/13 VERIFIED** | Python `3.12.10` + `harbor==0.25.0`, Docker `less` fix (`FF-03`), LF enforcement (`0` CRLF), `20/20` Docker Harbor trials green |
| **B. Task Quality** | `Q1`–`Q6` | **6/6 VERIFIED** | `evidence/diversity_audit.json` (`5/5` axes, `0` overlaps), `lint_instruction_markdown` (`0` issues), `25/25` (`100%`) AST mutants killed |
| **C. Process / Delivery** | `P1`–`P5` | **5/5 VERIFIED** | CLI-first YAGNI, `MODELS_AND_TOOLS.md` compiled, clean-room clone passed, `DEMO_SCRIPT.md` ready for final narrated video capture |
| **D. Compliance** | `C1`–`C4` | **4/4 VERIFIED** | `pallets/click@8.5.1` (`BSD-3-Clause`), zero bug-fix/exploit/network tasks, `0` secret hits |
| **E. Top 10 Risk Register** | Ranks `1`–`10` | **10/10 MITIGATED** | Verified in `evidence/VALIDATION_REPORT.md` and `evidence/FAILURES_AND_FIXES.md` |
