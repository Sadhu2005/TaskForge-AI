# Innodata AI Hackathon — Timeline & Milestones

> **Purpose:** Phase schedule working backward from the Dec 20 finalist presentation.  
> **Track:** Track 1 — Coding Task Factory  
> **Note:** Adjust dates to match your local hackathon calendar; keep an internal buffer.

---

## 1. Key Dates (Anchor Points)

| Anchor | Date | Significance |
|--------|------|--------------|
| Hackathon start | (Day 0) | Team formation, repo selection, environment setup |
| Finalist presentations | December 20 | Live presentation for finalist teams |
| Internal submission deadline | Dec 13 (1 week early) | Buffer before any external deadline |

---

## 2. Phase Schedule (6 Phases)

| Phase | Goal | Duration | Exit Criteria |
|-------|------|----------|---------------|
| **Phase 0** | Setup & Repo Selection | Days 0–2 | Docker, Harbor 0.25.x, Git installed; 1 repo chosen; build + tests pass at release tag; `base_commit` recorded |
| **Phase 1** | Pipeline Skeleton | Days 2–5 | Repo-ingest module; LLM feature ideation; task package templates created; pipeline can generate a skeleton task package |
| **Phase 2** | Task Generation (5 tasks) | Days 5–9 | 5 substantively different task packages complete (instruction.md, solution/, tests/, environment/, task.toml) |
| **Phase 3** | Harbor Validation | Days 9–11 | nop=0.0 and oracle=1.0 for all 5 tasks; logs captured; environmental crashes fixed |
| **Phase 4** | Mutation Testing & Evidence | Days 11–12 | Mutants created; feature tests detect breaks; validation evidence compiled |
| **Phase 5** | Deliverables | Days 12–16 | Runnable source, sample outputs, validation evidence, technical explanation, demo video all complete |
| **Phase 6** | Submission | Day 16–17 | Final review vs. judging criteria; submission package ready before internal deadline |

---

## 3. Week-by-Week View

| Week | Focus |
|------|-------|
| Week 1 | Phase 0–1: Environment setup, repo selection, pipeline skeleton |
| Week 2 | Phase 2–3: Generate 5 tasks; Harbor validation (nop + oracle) |
| Week 3 | Phase 4–6: Mutation testing, deliverables, demo video, submission |

---

## 4. Daily Checkpoints (Suggested)

- **Daily standup:** What was validated yesterday? What's blocked? Edge cases encountered?
- **End of Phase 0:** Can the chosen repo build and pass tests in Docker?
- **End of Phase 2:** Do all 5 task folders exist with all 5 components?
- **End of Phase 3:** Is nop=0.0 and oracle=1.0 for all 5 tasks?
- **End of Phase 5:** Are all 5 deliverables complete and the demo video recorded?
- **Pre-submission:** Full edge-case review (EDGE_CASES.md §F) + deliverables checklist (DELIVERABLES.md §4)

---

## 5. Buffer & Contingency

- Keep **1 week buffer** before the submission deadline for unexpected Docker/Harbor issues.
- If a task fails validation, have a **backup task** ready to swap in.
- If jsoncpp build proves too unstable, fall back to click (already the primary choice).
- Record the demo video **early** (Phase 4) in case of last-minute issues.
