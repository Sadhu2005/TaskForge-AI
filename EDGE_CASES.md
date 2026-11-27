# Innodata AI Hackathon — 360° Edge Cases & Risk Mitigation

> **Purpose:** Consolidated edge-case analysis across technical, task-quality, process, and compliance dimensions.  
> **Use:** Review during every phase; add new cases as they emerge.

---

## How to Use This Document

- Treat each edge case as a **pre-mortem**: assume it will happen, then plan the mitigation.
- Review the relevant category at the start of each phase.
- Add new edge cases to this file as they are discovered during implementation.
- Mark mitigations as ✅ (done) or ⬜ (pending) in your tracking.

---

## A. Technical / Infrastructure Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| T1 | Docker daemon not running / unavailable in judge environment | All Harbor runs fail; null reward | Document Docker requirement; include `docker info` check in setup script; containerize the pipeline itself |
| T2 | Harbor CLI version != 0.25.x | Validation commands fail or behave unexpectedly | Pin `harbor==0.25.*`; verify `harbor --version` in setup; fail fast on mismatch |

## C. Process / Delivery Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| P1 | Team member unavailability | Delivery delay | Solo-friendly design; document all decisions; modular pipeline |
| P2 | Walkthrough demo video fails / poor quality | Deliverable incomplete | Record early (Phase 4–5); keep script short; backup screen-recording tool |
| P3 | Technical explanation missing model/tool declarations | Documentation non-compliance | Maintain running `MODELS_AND_TOOLS.md`; include in technical explanation |
| P4 | Submission deadline missed | Disqualification | Work backward from Dec 20 finalist date; internal deadline 1 week early; timebox phases |
| P5 | Judges run in different standardized Docker env | Reproducibility risk | Test pipeline in clean Docker container; pin all dependency versions; provide exact setup instructions |

## D. Compliance Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| C1 | Using Django/Flask/FastAPI/React/Java/Kotlin repo | Disqualified (not permitted) | Strictly use one of the 3 compulsory repos |
| C2 | Bug-fix task submitted instead of feature | Out of scope | Gate task ideation: "new feature or behaviour change only"; review each task type |
| C3 | Starting from modified repository | Violates task-origin rule | Always checkout clean `base_commit`; never apply local mods before task generation |
| C4 | Undeclared model/tool usage | Documentation non-compliance | List every model, agent, and tool used in technical explanation |

## E. Top 10 Risk Register

| Rank | Risk | Probability | Impact | Key Mitigation |
|------|------|-------------|--------|----------------|
| 1 | Docker/Harbor environment fails in judge env | Medium | High | Validate in clean container; pin versions; document setup |
| 2 | Oracle reward < 1.0 due to patch/test issues | Medium | High | Test apply on fresh clone; second-person review |
| 3 | Task variation deemed superficial | Low | High | Define 5 variation dimensions upfront; pairwise review |
| 4 | Build too slow (jsoncpp C++) | Medium | Medium | Start with click; optimize Dockerfile caching |
| 5 | Flaky feature tests | Medium | Medium | Repeat runs; pin seeds; exclude timing tests |
| 6 | Model API limits | Low | Medium | Cache outputs; offline fallback |
| 7 | Demo video issues | Low | Medium | Record early; backup tool |
| 8 | Deadline slip | Low | High | Internal deadline -7 days; timebox phases |
| 9 | Repo choice mismatch with team skills | Low | Medium | Repo selection matrix; switch early if needed |
| 10 | Missing validation evidence | Low | Medium | Automate log capture; checklist per task |

## F. Edge-Case Review Cadence

| When | Review |
|------|--------|
| Phase 0 (setup) | T1, T2, T3, C1, C3 |
| Phase 1–2 (task generation) | T4, T5, Q1–Q6, C2 |
| Phase 3 (validation) | T6–T12, D3 evidence |
| Phase 4–5 (deliverables) | P1–P5, C4 |
| Pre-submission | Full A–E review + Top 10 register |

| T3 | base_commit repo does not build or existing tests fail | Invalid starting point; violates requirements | Verify `build + test pass` at the chosen commit **before** generating tasks; prefer release tags |
| T4 | Chosen commit too old / feature already exists upstream | Violates feature-novelty rule | Check git log / changelog after base_commit; ensure proposed features absent at that commit |
| T5 | Reference solution patch fails to apply cleanly | Oracle run fails; reward ≠ 1.0 | Generate patch with `git diff` against base_commit; test apply on fresh clone; `git apply --check` |
| T6 | Regression tests (pass_to_pass) fail after oracle applied | Reward forced to 0.0 | Curate pass_to_pass from existing suite; run in oracle pass; exclude flaky tests |
| T7 | Feature tests flaky / non-deterministic | Oracle reward < 1.0 or inconsistent | Run feature tests multiple times; pin test order/seeds; exclude timing-dependent tests |
| T8 | Tests require external network or real credentials | Out of scope (security rule) | Avoid network-dependent tests; use mocks/fixtures; declare no credentials |
| T9 | Feature is a security vulnerability / exploit | Disqualification risk | Restrict feature ideation to standard feature development; security-review each task |
| T10 | Model API rate limits / missing keys | Pipeline stalls during ideation/solution gen | Cache LLM outputs; allow offline/manual fallback; declare models in tech doc; keys in env vars only |
| T11 | Docker build timeout (esp. C++ jsoncpp build) | Validation never completes | Optimize Dockerfile layer caching; set build timeout; prefer click/zod for speed |
| T12 | Harbor runs inside container; volume/permissions issues | Output logs not accessible | Use `--no-delete -y`; mount output dir; verify out_dir contents after each run |

## B. Task Quality Edge Cases

| # | Edge Case | Impact | Mitigation |
|---|-----------|--------|------------|
| Q1 | Tasks differ only by rewording/renaming | Violates variation strategy | Define 5 distinct variation dimensions; review pairwise |
| Q2 | instruction.md ambiguous or incomplete | AI being evaluated can't implement correctly | Include context, objective, acceptance criteria, constraints, examples, test commands; second-person review |
| Q3 | Task too easy or too hard | Poor task quality score | Calibrate via oracle pass rate + estimated effort; target medium difficulty |
| Q4 | solution/ patch incomplete or incorrect | Oracle reward < 1.0 | Have a second developer implement from instruction.md alone and verify tests pass |
| Q5 | pass_to_pass missing existing regression tests | Validation matrix invalid | Derive pass_to_pass from repo's actual existing test suite at base_commit; document rationale |
| Q6 | fail_to_pass doesn't actually test the new feature | Reward metric meaningless | Ensure fail_to_pass tests fail at baseline (nop) and pass at oracle |
