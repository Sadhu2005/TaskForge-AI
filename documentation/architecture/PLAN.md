# Innodata AI Hackathon — Project Master Plan

> **Track:** Track 1 — Coding Task Factory  
> **Compulsory repository list:** pallets/click, colinhacks/zod, open-source-parsers/jsoncpp  
> **Framework:** Harbor == 0.25.x  
> **Status:** Planning / Pre-implementation  
> **Owner:** Solo / Team of 1–4

---

## 1. Executive Summary

The Innodata AI Hackathon (Track 1) requires participants to build an **automated Coding Task Factory pipeline** that:

1. Clones one of the three compulsory public repositories at a chosen **real, recent, stable starting commit** (a release tag is ideal).
2. Continuously produces **5 distinct, substantively different feature-development task packages** from that single repository.
3. Packages each task per the **Harbor 0.25.x** task package specification.
4. Validates every task through Harbor's two-pass matrix: **Baseline (nop)** → reward 0.0 and **Oracle (oracle)** → reward 1.0.
5. Delivers a runnable pipeline, sample task packages, validation evidence, a technical explanation, and a walkthrough demo video.

**Key constraint:** Arbitrary repositories, and projects built in Django, Flask, FastAPI, React, Java, or Kotlin are **not permitted**. We must choose exactly one of the three listed repositories.


---

## 7. Risk Register (Top 10)

| Rank | Risk | Probability | Impact | Owner | Mitigation |
|------|------|-------------|--------|-------|------------|
| 1 | Docker/Harbor environment fails in judge env | Medium | High | All | Validate in clean container; pin versions; document setup |
| 2 | Oracle reward < 1.0 due to patch/test issues | Medium | High | Task author | Test apply on fresh clone; second-person review |
| 3 | Task variation deemed superficial | Low | High | Ideation lead | Define 5 variation dimensions upfront; pairwise review |
| 4 | Build too slow (jsoncpp C++) | Medium | Medium | Infra lead | Start with click; optimize Dockerfile caching |
| 5 | Flaky feature tests | Medium | Medium | Test author | Repeat runs; pin seeds; exclude timing tests |
| 6 | Model API limits | Low | Medium | Pipeline lead | Cache outputs; offline fallback |
| 7 | Demo video issues | Low | Medium | Presenter | Record early; backup tool |
| 8 | Deadline slip | Low | High | Team lead | Internal deadline -7 days; timebox phases |
| 9 | Repo choice mismatch with team skills | Low | Medium | Team lead | Repo selection matrix; switch early if needed |
| 10 | Missing validation evidence | Low | Medium | All | Automate log capture; checklist per task |

---

## 8. Success Criteria (Alignment to Judging Criteria)

| Judging Criterion | Weight | How We Satisfy |
|-------------------|--------|----------------|
| Implementation & Repeatability | High | Automated pipeline; clean repo; setup instructions; judges can run in Docker |
| Validity & Validation Evidence | High | Strict Harbor matrix (nop=0.0, oracle=1.0); logs; mutation testing evidence |
| Task Quality & Novelty | Medium | 5 substantively different features; clear instruction.md; features absent upstream |
| Technical Explanation | Medium | Design decisions, assumptions, reused components, model choices, variation strategy |
| Walkthrough Demo | Medium | Video showing end-to-end pipeline |

---

## 9. Immediate Next Steps (Phase 0)

1. [ ] Install Docker Desktop / Engine; verify `docker info`
2. [ ] Install Harbor CLI 0.25.x; verify `harbor --version`
3. [ ] Install Git; verify `git --version`
4. [ ] Clone all 3 compulsory repos to compare
5. [ ] Choose one repository; checkout a release tag; verify build + tests pass
6. [ ] Record full 40-char commit hash → will go in `task.toml` `base_commit`
7. [ ] Create `TEMPLATES/` directory with task.toml, instruction.md, Dockerfile, JSON test templates
8. [ ] Initialize pipeline repo with README + setup instructions

---

## 10. Document Index

| Document | Purpose |
|----------|---------|
| `PLAN.md` | This master plan (phases, edge cases, risks, success criteria) |
| `RESEARCH.md` | Research on Harbor 0.25.x and the 3 compulsory repositories |
| `REPO_ANALYSIS.md` | Detailed comparison & final repo recommendation |
| `TASK_SPEC.md` | Detailed spec for each of the 5 task packages |
| `HARBOR_VALIDATION.md` | Harbor validation matrix, commands, expected rewards |
| `EDGE_CASES.md` | Consolidated 360° edge cases & mitigations |
| `DELIVERABLES.md` | Deliverables checklist & evaluation alignment |
| `TIMELINE.md` | Milestones and schedule |
| `TEMPLATES/*.*` | Reusable templates for task packages |


---

## 6. 360° Edge Cases & Risk Mitigation

This section enumerates edge cases across technical, process, quality, and compliance dimensions, with concrete mitigations.

### 6.1 Technical / Infrastructure Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| T1 | Docker daemon not running / unavailable in judge environment | All Harbor runs fail; null reward | Document Docker requirement; include `docker info` check in setup script; containerize the pipeline itself |
| T2 | Harbor CLI version != 0.25.x | Validation commands fail or behave unexpectedly | Pin `harbor==0.25.*`; verify `harbor --version` in setup; fail fast on mismatch |
| T3 | base_commit repo does not build or existing tests fail | Invalid starting point; violates R3/R6 | Verify `build + test pass` at the chosen commit **before** generating tasks; prefer release tags |
| T4 | Chosen commit too old / feature already exists upstream | Violates R7 (feature novelty) | Check git log / changelog after base_commit; ensure proposed features are absent at that commit |
| T5 | Reference solution patch fails to apply cleanly | Oracle run fails; reward ≠ 1.0 | Generate patch with `git diff` against base_commit; test apply on fresh clone; use `git apply --check` |
| T6 | Regression tests (pass_to_pass) fail after oracle applied | Reward forced to 0.0 | Curate pass_to_pass carefully from existing suite; run them in oracle pass; exclude flaky tests |
| T7 | Feature tests flaky / non-deterministic | Oracle reward < 1.0 or inconsistent | Run feature tests multiple times; pin test order/seeds; exclude timing-dependent tests |
| T8 | Tests require external network or real credentials | Out of scope per security rules (R13) | Avoid network-dependent tests; use mocks/fixtures; declare no credentials |
| T9 | Feature is a security vulnerability / exploit | Disqualification risk | Restrict feature ideation to standard feature development; security-review each task |
| T10 | Model API rate limits / missing keys | Pipeline stalls during ideation/solution gen | Cache LLM outputs; allow offline/manual fallback; declare models in tech doc; keys in env vars only |
| T11 | Docker build timeout (esp. jsoncpp C++ build) | Validation never completes | Optimize Dockerfile layer caching; set build timeout; prefer click/zod for speed |
| T12 | Harbor runs inside container; volume/permissions issues | Output logs not accessible | Use `--no-delete -y`; mount output dir; verify out_dir contents after each run |

### 6.2 Task Quality Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| Q1 | Tasks differ only by rewording/renaming | Violates R5 (variation strategy) | Define 5 distinct variation dimensions (new CLI flag, new schema method, new JSON parser option, error-handling mode, output format); review pairwise for substantive difference |
| Q2 | instruction.md ambiguous or incomplete | AI being evaluated can't implement correctly | Include: context, requirements, acceptance criteria, constraints, example inputs/outputs, test commands; review with a second person |
| Q3 | Task too easy or too hard | Poor task quality score | Calibrate difficulty by measuring oracle pass rate and estimated effort; target medium difficulty |
| Q4 | solution/ patch incomplete or incorrect | Oracle reward < 1.0 | Have a second developer implement from instruction.md alone and verify tests pass |
| Q5 | pass_to_pass missing existing regression tests | Validation matrix invalid | Derive pass_to_pass from the repo's actual existing test suite at base_commit; document selection rationale |
| Q6 | fail_to_pass doesn't actually test the new feature | Reward metric meaningless | Ensure fail_to_pass tests fail at baseline (nop) and pass at oracle |

### 6.3 Process / Delivery Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| P1 | Team member unavailability | Delivery delay | Solo-friendly design; document all decisions; modular pipeline |
| P2 | Walkthrough demo video fails / poor quality | Deliverable incomplete | Record early (Phase 4-5); keep script short; backup screen-recording tool |
| P3 | Technical explanation missing model/tool declarations | Violates R14 | Maintain running `MODELS_AND_TOOLS.md` appendix; include in technical explanation |
| P4 | Submission deadline missed | Disqualification | Work backward from Dec 20 finalist date; internal deadline 1 week early; timebox phases |
| P5 | Judges run in different standardized Docker env | Reproducibility risk | Test pipeline in clean Docker container; pin all dependency versions; provide exact setup instructions |

### 6.4 Compliance Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| C1 | Using Django/Flask/FastAPI/React/Java/Kotlin repo | Disqualified (not permitted) | Strictly use one of the 3 compulsory repos |
| C2 | Bug-fix task submitted instead of feature | Out of scope | Gate task ideation: "new feature or behaviour change only"; review each task type |
| C3 | Starting from modified repository | Violates R6 | Always checkout clean `base_commit`; never apply local mods before task generation |
| C4 | Undeclared model/tool usage | Documentation non-compliance | List every model, agent, and tool used in technical explanation |


---

## 5. Repository Selection Analysis (Compulsory List)

Participants choose **exactly one**. The choice should align with team language proficiency and Docker build simplicity.

| Repository | Language | Domain | Test Runner | Build Complexity | Pros | Cons / Risks |
|------------|----------|--------|-------------|------------------|------|--------------|
| **pallets/click** | Python | CLI toolkit | pytest | Low (`pip install -e .`) | Easiest Docker image; fast test iteration; rich CLI feature surface for task ideas; Python pipeline natural fit | Simpler codebase = fewer deep feature opportunities |
| **colinhacks/zod** | TS/JS | Schema validation | vitest | Medium (Node, pnpm, build) | Modern, active; clear schema API; good feature surface | Node/pnpm version pinning; build step adds Docker complexity |
| **open-source-parsers/jsoncpp** | C++ | JSON library | CMake + ctest | High (C++ compiler, CMake) | C++ domain distinct; stable API | Slow builds; compiler/CMake version fragility; longest feedback loop |

### Recommendation
**Start with pallets/click** for the first working pipeline (lowest build complexity, fastest validation loop). If time permits, replicate the pipeline pattern for zod or jsoncpp as a stretch goal. This de-risks Docker/Harbor environment issues early.

> Final repo decision must be recorded in `task.toml` under `base_commit` and the technical documentation.


---

## 4. Phase-by-Phase Execution Plan

| Phase | Goal | Key Activities | Exit Criteria |
|-------|------|----------------|---------------|
| **Phase 0** | Setup & Repo Selection | Install Docker, Harbor CLI 0.25.x, Git; clone all 3 candidate repos; pick one; verify build + tests at release tag | Environment verified; 1 repo selected + base_commit recorded |
| **Phase 1** | Pipeline Skeleton | Build repo-ingest module; LLM feature ideation; task package scaffolding (templates) | Pipeline can generate a task package skeleton |
| **Phase 2** | Task Generation (5 tasks) | Generate 5 substantively different tasks; write instruction.md, solution patch, test lists, Dockerfile, task.toml | 5 complete task packages exist |
| **Phase 3** | Harbor Validation | Run nop + oracle passes for all 5 tasks; log rewards; fix environmental crashes | All 5 tasks: nop=0.0, oracle=1.0 |
| **Phase 4** | Mutation Testing | Deliberately break reference impls; confirm feature tests detect breaks | Mutation evidence documented |
| **Phase 5** | Deliverables | Runnable source, sample outputs, validation evidence, technical explanation, demo video | All 5 deliverables complete |
| **Phase 6** | Submission | Final review against judging criteria; submit before deadline | Submission package ready |


---

## 3. High-Level Pipeline Architecture

```
┌─────────────────────────────────────────────────────────────┐
│  CODING TASK FACTORY PIPELINE                               │
├─────────────────────────────────────────────────────────────┤
│  1. REPO INGEST                                             │
│     - Clone chosen repo at base_commit                      │
│     - Verify build + existing test suite passes             │
│     - Record 40-char hash in task.toml                      │
│                                                             │
│  2. FEATURE DISCOVERY / IDEATION                            │
│     - Mine repo (issues, PRs, docs, changelog, README)      │
│     - LLM proposes 5+ candidate features (not upstream)     │
│     - Filter for: novelty, feasibility, testability         │
│                                                             │
│  3. TASK SPECIFICATION                                      │
│     - Generate instruction.md per task                      │
│     - Write reference solution patch (solution/)            │
│     - Author fail_to_pass.json + pass_to_pass.json          │
│     - Write Dockerfile (environment/)                       │
│     - Write task.toml                                       │
│                                                             │
│  4. HARBOR VALIDATION (automated, repeatable)               │
│     - harbor run -p <task> -a nop -k 1  → expect 0.0        │
│     - harbor run -p <task> -a oracle -k 1 → expect 1.0      │
│     - Log results, capture failure cases                    │
│                                                             │
│  5. MUTATION TESTING (recommended)                          │
│     - Break reference impl; confirm feature tests fail      │
│                                                             │
│  6. PACKAGE & DELIVER                                       │
│     - Tag to starting commit                                │
│     - Compile validation evidence + tech doc + demo video   │
└─────────────────────────────────────────────────────────────┘
```


---

## 2. Requirements Breakdown (from guidelines)

| # | Requirement | Detail |
|---|-------------|--------|
| R1 | Track selection | Track 1: Coding Task Factory (automated pipeline, not hand-crafted tasks) |
| R2 | Repository | Exactly one of: pallets/click (Python/pytest), colinhacks/zod (TS/pnpm+vitest), open-source-parsers/jsoncpp (C++/CMake+ctest) |
| R3 | Starting commit | Real, recent, stable commit (release tag ideal); repo must build + pass existing tests at this commit; full 40-char hash recorded in `task.toml` under `base_commit` |
| R4 | Pipeline language | Any language (Python suggested); generated tasks must run using the repo's own language, deps, and test runner |
| R5 | Task count & variation | 5 distinct, substantively different tasks; differ in behaviour/rules/interactions — not mere rewording/renaming |
| R6 | Task origin | Every task starts from a real commit where all existing tests pass; cannot start from a modified repo; bug-fix tasks out of scope |
| R7 | Feature novelty | Generated features must **not exist upstream** |
| R8 | Framework | Harbor == 0.25.x (`pip install "harbor==0.25.*"`) |
| R9 | Infrastructure | Docker running; Harbor CLI 0.25.x on PATH; Git installed; Model API keys in env vars |
| R10 | Task package | 5 components: `instruction.md`, `solution/`, `tests/`, `environment/`, `task.toml` |
| R11 | Validation matrix | Baseline (nop) → reward 0.0; Oracle (oracle) → reward 1.0; regression failure → 0.0; all feature pass → 1.0; null = environmental crash |
| R12 | Deliverables | Runnable source code, sample outputs, validation evidence, technical explanation, walkthrough demo video |
| R13 | Security scope | Security features permitted if standard feature dev; out of scope: vulnerabilities, malicious code, tests needing external network/real credentials |
| R14 | Declarations | All models/tools used must be declared in technical documentation |
