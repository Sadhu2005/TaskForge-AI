# Innodata AI Hackathon — Harbor 0.25.0 Validation Guide

> **Purpose:** Verified Harbor `0.25.0` validation matrix, commands, reward calculation, and troubleshooting.
> **Framework:** Harbor `0.25.0` (`pip install "harbor==0.25.*"`, Python >= 3.12, Docker Linux engine)

---

## 1. Two-Pass Validation Matrix

| Pass | Exact Command | Applies `solution/solve.sh`? | Expected Reward | Meaning |
|------|---------------|------------------------------|-----------------|---------|
| **Baseline (`nop`)** | `harbor run -p <task_dir> -a nop -e docker -k 1 -o <out_dir> --no-delete -y` | No | **`0.0`** | Baseline `base_commit` untouched; all `pass_to_pass` pass, `fail_to_pass` fail |
| **Oracle (`oracle`)** | `harbor run -p <task_dir> -a oracle -e docker -k 1 -o <out_dir> --no-delete -y` | Yes | **`1.0`** | `solve.sh` applies `patch.diff`; all `fail_to_pass` and `pass_to_pass` pass |

Additional quality gates run by TaskForge-AI:
- **Static & Schema Check:** Harbor `0.25.0` `Task(task_dir)` / `TaskConfig` schema validation + LF line-ending check + `git apply --check`.
- **Stability Gate:** Repeated runs (`-k 3` or 3 sequential fresh containers) confirming `0%` flakiness.
- **AST Mutation Gate:** Diff-scoped Python AST mutants achieving `>= 80%` (target `100%`) kill rate against `fail_to_pass`.

---

## 2. Strict Track 1 Reward Computation (`tests/grade.py`)

`tests/test.sh` executes `/tests/grade.py`, which writes the scalar float to `/logs/verifier/reward.txt` and diagnostic details to `/logs/verifier/grade_report.json`:

| Condition | Reward in `/logs/verifier/reward.txt` |
|-----------|---------------------------------------|
| Any `pass_to_pass` regression test fails | **`0.0`** |
| All `pass_to_pass` pass AND all `fail_to_pass` pass | **`1.0`** |
| All `pass_to_pass` pass AND some `fail_to_pass` pass | `passed_f2p / total_f2p` |
| Container build error / CRLF crash / missing reward file | **`null`** (environmental crash) |

---

## 3. Troubleshooting Verified Failure Modes

| Symptom | Root Cause | Fix |
|---------|------------|-----|
| `reward = null` with `/bin/bash^M` | Windows CRLF in `solve.sh` or `test.sh` | Enforce LF via `.gitattributes`, `fs_utils.py`, and `npm run check:governance` |
| `24 failed` in `test_echo_via_pager` | Missing `less` binary in `python:3.12-slim` | Install `git less` in `environment/Dockerfile` |
| `pip install harbor` fails with `No matching distribution` | Host Python < 3.12 | Use Python 3.12 `.venv` (`harbor==0.25.0` requires `>=3.12`) |
| `task.toml` Pydantic error | Custom top-level tables (`[repository]`, `[license]`) | Put repo/commit/license fields under `[metadata]` and `schema_version = "1.4"` |
| `nop` reward > `0.0` | Feature test already passes on baseline | Strengthen `fail_to_pass` test so every case requires the new behavior |
| `oracle` reward < `1.0` | Patch hunk mismatch or regression break | Generate patch via isolated `git worktree` `git diff`; check `grade_report.json` |
