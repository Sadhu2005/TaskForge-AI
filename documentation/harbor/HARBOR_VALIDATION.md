# Innodata AI Hackathon — Harbor Validation Guide

> **Purpose:** Harbor 0.25.x validation matrix, commands, expected rewards, and troubleshooting.  
> **Framework:** Harbor == 0.25.x (`pip install "harbor==0.25.*"`)

---

## 1. Validation Matrix (Two Standard Passes)

Harbor evaluates each task package inside an isolated Docker container by executing two passes:

| Pass | Command | Applies solution? | Expected reward | Expected outcome |
|------|---------|-------------------|-----------------|------------------|
| **Baseline (nop)** | `harbor run -p <task_dir> -a nop -k 1 -o <out_dir> --no-delete -y` | No | **0.0** | Repo untouched; feature tests fail; existing regression tests pass |
| **Oracle (oracle)** | `harbor run -p <task_dir> -a oracle -k 1 -o <out_dir> --no-delete -y` | Yes | **1.0** | Reference patch applied; all feature + regression tests pass |

- `<task_dir>` = path to the task package folder
- `<out_dir>` = output directory for logs/artifacts (`--no-delete -y` keeps them)

---

## 2. Reward Computation Rules

| Condition | Reward |
|-----------|--------|
| Any regression test (pass_to_pass) fails | **0.0** |
| All feature tests (fail_to_pass) pass | **1.0** |
| Otherwise | Share of passing feature tests (0.0 – 1.0) |
| Environmental crash (build/run failure) | **null** |

---

## 3. Step-by-Step Validation Procedure

For each of the 5 tasks:

```
Step 1: Run baseline (nop) pass
  harbor run -p tasks/task_1 -a nop -k 1 -o outputs/task_1/nop --no-delete -y
  Expected: reward = 0.0

Step 2: Run oracle pass
  harbor run -p tasks/task_1 -a oracle -k 1 -o outputs/task_1/oracle --no-delete -y
  Expected: reward = 1.0

Step 3: Compare rewards
  - nop must be 0.0 (if not, feature test may already pass at baseline → task invalid)
  - oracle must be 1.0 (if not, patch/tests are broken → fix solution or tests)

Step 4: Capture evidence
  - Save logs from <out_dir>
  - Record reward values
  - Document any failures or environmental crashes
```

---

## 4. Expected Results per Task

| Task | Baseline (nop) | Oracle (oracle) | Status |
|------|----------------|-----------------|--------|
| Task 1 | 0.0 | 1.0 | ✅ Valid |
| Task 2 | 0.0 | 1.0 | ✅ Valid |
| Task 3 | 0.0 | 1.0 | ✅ Valid |
| Task 4 | 0.0 | 1.0 | ✅ Valid |
| Task 5 | 0.0 | 1.0 | ✅ Valid |

> All 5 tasks must pass both checks before submission.

---

## 5. Troubleshooting Common Failures

| Symptom | Likely Cause | Fix |
|---------|--------------|-----|
| Reward = null | Docker build crashed / container exited | Check Dockerfile; pin dependency versions; increase build timeout |
| nop reward != 0.0 | fail_to_pass test already passes at baseline | Tighten the test so it genuinely requires the new feature |
| oracle reward != 1.0 | Patch doesn't apply OR feature test still fails OR regression test broke | Run `git apply --check`; fix patch; exclude flaky regression tests |
| Regression test fails at oracle | Solution broke existing behaviour | Narrow the patch; review pass_to_pass selection |
| Tests need network/credentials | Out of scope (security rule R13) | Replace with mocks/fixtures |
| Harbor version mismatch | `harbor --version` != 0.25.x | `pip install "harbor==0.25.*"`; verify before each run |

---

## 6. Validation Evidence Checklist

For each task, collect:
- [ ] `harbor run` command used (nop + oracle)
- [ ] Full stdout/stderr logs from both passes
- [ ] Reward values (nop = 0.0, oracle = 1.0)
- [ ] Docker build log (if any failure)
- [ ] Screenshots or text of passing/failing tests
- [ ] Notes on any manual fixes applied
- [ ] Mutation testing results (if performed)

These feed into the **Validation Evidence** deliverable and support the **Validity & Validation Evidence** judging criterion.
