# TaskForge-AI — Walkthrough Demo Script (Deliverable D5)

> **Target Runtime:** 4 minutes 00 seconds (3–5 minute sweet spot)  
> **Resolution / Font:** 1920×1080 (16:9), Terminal font >= 16pt (high-contrast dark theme), clean prompt, zero personal notifications visible  
> **Backup Plan:** Record primary capture with OBS Studio (MP4/H.264, 1080p30) and save a verified backup copy (`demo-backup.mp4`).

---

## Pre-Recording Checklist

- [ ] Docker Desktop is running (`docker info` returns cleanly)
- [ ] Python 3.12 virtual environment is active (`.\.venv\Scripts\Activate.ps1` / `source .venv/bin/activate`)
- [ ] `TASKFORGE_CACHE_DIR=evidence/replay_cache` is exported for crisp, zero-rate-limit live execution
- [ ] Terminal window zoomed to `>= 16pt` monospace font; microphone level tested with a 10-second sample clip
- [ ] Have `README.md` and `evidence/VALIDATION_REPORT.md` open in side tabs if switching between terminal and editor

---

## Timestamped Walkthrough Script

### Segment 1 — Problem Statement & Architecture (`0:00 – 0:35`)
**On Screen:** Root `README.md` architecture diagram & 5-task summary table.  
**Narration:**
> "Hi, I'm presenting **TaskForge-AI**, our automated Coding Task Factory for Track 1 of the Innodata AI Hackathon. Given a locked upstream Git commit — here `pallets/click` release `8.5.1` at commit `cf19179e` — TaskForge-AI autonomously maps the codebase via AST, ideates 5 orthogonal feature-development tasks, synthesizes verified patches inside isolated Git worktrees, generates adversarial pytest suites, packages Harbor `0.25.0` Docker benchmarks, and validates every task through a 5-gate verification matrix including `nop = 0.0`, `oracle = 1.0` across 3 stability runs, and diff-scoped Python AST mutation testing."

---

### Segment 2 — Stage 1 & 2: Repo Ingest, AST Indexing & 5-Axis Ideation (`0:35 – 1:15`)
**Commands to Run Live:**
```powershell
$env:TASKFORGE_CACHE_DIR = "evidence/replay_cache"
taskforge --replay ingest --skip-tests
taskforge --replay ideate
```
**Expected Output Highlights:**
- `ingest` reports `pallets/click`, 40-char `base_commit: cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, `380` AST-indexed public symbols.
- `ideate` outputs 5 distinct proposals spanning all 5 orthogonal axes (`duration-param-type`, `option-constraint-rules`, `group-command-aliases`, `command-json-schema-export`, `context-parameter-provenance`) passing `diversity_gate.py` with zero symbol overlap and zero upstream collisions.

**Narration:**
> "First, `taskforge ingest` verifies our clean locked commit and indexes 380 public Click symbols via Python's AST. Next, `taskforge ideate` produces 5 orthogonal additive features — parameter parsing, declarative option constraints, group command aliases, JSON schema export, and context provenance diagnostics — enforced by our automated diversity gate and anti-bugfix filter."

---

### Segment 3 — Stages 3–6: Spec-First Generation, Isolated Worktree Synthesis & Packaging (`1:15 – 2:00`)
**Commands to Run Live:**
```powershell
taskforge --replay generate --slug duration-param-type
ls tasks/duration-param-type
Get-Content tasks/duration-param-type/task.toml
```
**Expected Output Highlights:**
- Clean Harbor `0.25.0` folder (`instruction.md`, `task.toml` with `schema_version = "1.4"` and locked `base_commit`, `environment/Dockerfile`, `solution/patch.diff`, `solution/solve.sh`, `tests/test.sh`, `tests/grade.py`, `tests/fail_to_pass.json`, `tests/pass_to_pass.json`).
- Explain that `generate` linted `instruction.md` for anti-leakage, synthesized `patch.diff` inside an isolated `git worktree`, ran all 1,222 Click regression tests, proved RED on pristine base and GREEN on patch, and validated LF line endings + Harbor `Task` Pydantic schema.

---

### Segment 4 — Stage 7: Live Harbor `0.25.0` Docker Validation (`nop = 0.0` & `oracle = 1.0`) (`2:00 – 3:05`)
**Commands to Run Live:**
```powershell
harbor run -p tasks/duration-param-type -a nop -e docker -k 1 --no-delete -y
harbor run -p tasks/duration-param-type -a oracle -e docker -k 1 --no-delete -y
```
*(Pause briefly or highlight the reward summary line printed by Harbor `0.25.0` for both runs.)*  
**Expected Output Highlights:**
- `nop` run completes in `~23s` with **`reward = 0.0`** (1,231 `pass_to_pass` Linux container tests pass, 5 `fail_to_pass` feature tests fail on baseline).
- `oracle` run completes in `~25s` with **`reward = 1.0`** (`solve.sh` cleanly applies `patch.diff`, all 1,231 Click regression tests + all 5 feature tests pass).

**Narration:**
> "Now let's watch Harbor `0.25.0` execute the task inside a real Linux Docker container. With the `nop` agent, the container builds cleanly, all 1,231 baseline Click tests pass, our new feature tests fail as expected, and Harbor emits reward `0.0`. With the `oracle` agent, `solve.sh` applies our reference patch cleanly, all baseline and feature tests pass, and Harbor emits reward `1.0`."

---

### Segment 5 — Gate 5 AST Mutation Testing & Compiled D3 Evidence (`3:05 – 3:55`)
**Commands to Run Live:**
```powershell
taskforge --replay mutate --task tasks/duration-param-type
Get-Content evidence/VALIDATION_REPORT.md
```
**Expected Output Highlights:**
- `mutate` injects 5 diff-scoped Python AST mutants (`boundary_shift`, `remove_raise`, `invert_condition`, `alter_return`, `flip_boolean`) and kills **5/5 (100%)**.
- `evidence/VALIDATION_REPORT.md` shows the full 5-task table: **5/5 `nop = 0.0`**, **5/5 `oracle = 1.0` (`3/3` stability = 15/15 trials)**, and **25/25 (100.0%) AST mutants killed**.
- Briefly mention `evidence/FAILURES_AND_FIXES.md` (how Gate 5 caught two real default-argument test gaps in `duration-param-type` and `context-parameter-provenance` and hardened them from 80% to 100%).

**Narration:**
> "Finally, Gate 5 runs diff-scoped Python AST mutation testing against the generated patch to prove the test suite actually catches real logic bugs — killing 5 out of 5 mutants here, and 25 out of 25 across all five Click tasks. In fact, mutation testing caught two real untested default-argument gaps during development, which we hardened and documented in `evidence/FAILURES_AND_FIXES.md`. All 5 tasks, raw Harbor logs, tests, and full R14 model disclosures are reproducible offline in one command. Thank you!"

---

## Post-Recording Playback QA Checklist (`rev-11`)

- [ ] Total runtime is between `3:00` and `5:00`
- [ ] Narration audio is clear with no clipping, echo, or background hum
- [ ] Terminal font is sharp and legible at 1080p playback
- [ ] Both `nop` (`reward = 0.0`) and `oracle` (`reward = 1.0`) Harbor outputs are clearly readable on screen
- [ ] AST mutation `5/5 (100%)` output and `evidence/VALIDATION_REPORT.md` matrix are clearly shown
- [ ] Backup recording copy verified playable before submission
