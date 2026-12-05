# Innodata AI Hackathon — Deliverables & Evaluation Alignment

> **Purpose:** Defines the five submission deliverables and maps them to the judging criteria.  
> **Track:** Track 1 — Coding Task Factory

---

## 1. The Five Compulsory Deliverables

Per the guidelines, both tracks must submit a complete project package consisting of:

| # | Deliverable | Description |
|---|-------------|-------------|
| D1 | **Runnable Source Code** | Clean repository with complete setup and execution instructions |
| D2 | **Sample Outputs** | Inspectable task packages tagged to starting commits (Track 1) |
| D3 | **Validation Evidence** | Test logs, execution metrics, failure cases, documented manual fixes; mutation testing strongly recommended |
| D4 | **Technical Explanation** | Document detailing design decisions, core assumptions, reused components, model choices, task variation strategies |
| D5 | **Walkthrough Demo** | Video demonstration showing the pipeline operating end-to-end |

---

## 2. Deliverable Details

### D1 — Runnable Source Code
Contents:
- Pipeline source code (Python suggested)
- `requirements.txt` with pinned versions including `harbor==0.25.*`
- `README.md` with setup + execution instructions (Docker, Harbor CLI, Git, model API keys)
- Task package templates under `TEMPLATES/`
- All task packages under `tasks/`

Setup instructions must include:
1. Install Docker; verify `docker info`
2. Install Harbor CLI 0.25.x; verify `harbor --version`
3. Install Git
4. Set model API keys as environment variables
5. Run the pipeline end-to-end
6. Validate tasks via Harbor nop + oracle passes

### D2 — Sample Outputs
For Track 1: inspectable task packages tagged to starting commits.
- 5 task folders under `tasks/`
- Each tagged to its `base_commit` in `task.toml`
- `instruction.md`, `solution/`, `tests/`, `environment/Dockerfile`, `task.toml` complete

### D3 — Validation Evidence
- Harbor nop + oracle logs for all 5 tasks
- Reward values (nop = 0.0, oracle = 1.0)
- Execution metrics (build time, test run time)
- Documented failure cases and manual fixes
- Mutation testing evidence (strongly recommended)

### D4 — Technical Explanation
Sections:
- Pipeline architecture and design decisions
- Core assumptions (repo choice, base_commit, feature selection)
- Reused components (templates, LLM prompts, libraries)
- Model choices (which models/agents/tools used — **must be declared**)
- Task variation strategy (the 5 dimensions making tasks substantively different)
- How each requirement R1–R14 was satisfied

### D5 — Walkthrough Demo
- Video showing pipeline operating end-to-end
- Show: repo ingest → feature ideation → task generation → Harbor validation → results
- Keep concise; record early; backup recording tool available

---

## 3. Judging Criteria & Weight Distribution

| Criterion | Weight | What Judges Evaluate | Which Deliverable |
|-----------|--------|----------------------|-------------------|
| Implementation & Repeatability | High | Automated pipeline reliability; standardized Docker execution; setup instructions | D1, D2 |
| Validity & Validation Evidence | High | Strict adherence to validation matrix; test suite integrity; logs/metrics | D3 |
| Task Quality & Novelty | Medium | Feature realisticness; requirement clarity; meaningful task variation | D2, D4 |
| Technical Explanation | Medium | Design decisions, assumptions, reused components, model choices, variation strategy | D4 |
| Walkthrough Demo | Medium | End-to-end pipeline demo video | D5 |

---

## 4. Deliverables Readiness Checklist

Before submission, confirm:

- [ ] D1: Source code runs cleanly; README setup instructions verified by a second person
- [ ] D2: 5 complete task packages under `tasks/`; each tagged to base_commit
- [ ] D3: Harbor logs for all 5 tasks; nop=0.0, oracle=1.0; mutation evidence included
- [ ] D4: Technical explanation covers all sections; all models/tools declared
- [ ] D5: Demo video recorded, plays correctly, shows end-to-end pipeline
- [ ] All 3 compulsory repos evaluated; `pallets/click` chosen and `base_commit` recorded in `task.toml` `[metadata]`
- [ ] No Django/Flask/FastAPI/React/Java/Kotlin repo used
- [ ] No bug-fix tasks; no security-vulnerability tasks; no network/credential tests
- [ ] All models and tools declared in documentation
