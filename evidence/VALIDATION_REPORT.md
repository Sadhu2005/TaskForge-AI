# TaskForge-AI — Validation Report (Deliverable D3)

- **Generated (UTC):** `2026-12-05T05:36:06.476971+00:00`
- **Target Repository:** `pallets/click` (release `8.5.1`)
- **Locked `base_commit`:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Overall Gate Verdict:** `PASS`

## 1. Per-Task 5-Gate Summary

| Task Slug | Gate 1 (Schema/LF) | Gate 2 (`nop`) | Gate 3 (`oracle`) | Gate 4 (Stability) | Gate 5 (Mutation Kill) | Verdict |
|-----------|--------------------|----------------|-------------------|--------------------|------------------------|---------|
| `duration-param-type` | PASS | `0.0` (23.391s) | `1.0` (29.282s) | 3/3 = 1.0 | 100.0% (5/5) | **PASS** |
| `option-constraint-rules` | PASS | `0.0` (24.844s) | `1.0` (31.062s) | 3/3 = 1.0 | 100.0% (5/5) | **PASS** |
| `group-command-aliases` | PASS | `0.0` (25.234s) | `1.0` (31.954s) | 3/3 = 1.0 | 100.0% (5/5) | **PASS** |
| `command-json-schema-export` | PASS | `0.0` (24.734s) | `1.0` (32.406s) | 3/3 = 1.0 | 100.0% (5/5) | **PASS** |
| `context-parameter-provenance` | PASS | `0.0` (25.032s) | `1.0` (31.063s) | 3/3 = 1.0 | 100.0% (5/5) | **PASS** |

## 2. AST Mutation Matrix

### `duration-param-type`
| Mutant ID | Operator | Location | Status | Duration |
|-----------|----------|----------|--------|----------|
| `m1-boundary_shift` | `boundary_shift` | `src/click/types.py:1498` | **KILLED** | 1.156s |
| `m2-remove_raise` | `remove_raise` | `src/click/types.py:1454` | **KILLED** | 1.125s |
| `m3-invert_condition` | `invert_condition` | `src/click/types.py:1454` | **KILLED** | 0.922s |
| `m4-alter_return` | `alter_return` | `src/click/types.py:1467` | **KILLED** | 0.938s |
| `m5-flip_boolean` | `flip_boolean` | `src/click/types.py:1452` | **KILLED** | 0.938s |

### `option-constraint-rules`
| Mutant ID | Operator | Location | Status | Duration |
|-----------|----------|----------|--------|----------|
| `m1-boundary_shift` | `boundary_shift` | `src/click/core.py:1443` | **KILLED** | 1.016s |
| `m2-remove_raise` | `remove_raise` | `src/click/core.py:3122` | **KILLED** | 0.969s |
| `m3-invert_condition` | `invert_condition` | `src/click/core.py:1398` | **KILLED** | 1.047s |
| `m4-alter_return` | `alter_return` | `src/click/core.py:1428` | **KILLED** | 0.937s |
| `m5-flip_boolean` | `flip_boolean` | `src/click/core.py:3122` | **KILLED** | 1.266s |

### `group-command-aliases`
| Mutant ID | Operator | Location | Status | Duration |
|-----------|----------|----------|--------|----------|
| `m1-boundary_shift` | `boundary_shift` | `src/click/core.py:1828` | **KILLED** | 1.375s |
| `m2-remove_raise` | `remove_raise` | `src/click/core.py:1826` | **KILLED** | 0.984s |
| `m3-invert_condition` | `invert_condition` | `src/click/core.py:1820` | **KILLED** | 1.141s |
| `m4-alter_return` | `alter_return` | `src/click/core.py:1843` | **KILLED** | 0.968s |
| `m5-flip_boolean` | `flip_boolean` | `src/click/core.py:1826` | **KILLED** | 0.937s |

### `command-json-schema-export`
| Mutant ID | Operator | Location | Status | Duration |
|-----------|----------|----------|--------|----------|
| `m1-alter_return` | `alter_return` | `src/click/core.py:1101` | **KILLED** | 0.984s |
| `m2-flip_boolean` | `flip_boolean` | `src/click/core.py:1095` | **KILLED** | 1.047s |
| `m3-flip_boolean` | `flip_boolean` | `src/click/core.py:1096` | **KILLED** | 1.171s |
| `m1-invert_condition` | `invert_condition` | `src/click/formatting.py:328` | **KILLED** | 1.172s |
| `m2-alter_return` | `alter_return` | `src/click/formatting.py:336` | **KILLED** | 1.109s |

### `context-parameter-provenance`
| Mutant ID | Operator | Location | Status | Duration |
|-----------|----------|----------|--------|----------|
| `m1-boundary_shift` | `boundary_shift` | `src/click/core.py:990` | **KILLED** | 1.016s |
| `m2-invert_condition` | `invert_condition` | `src/click/core.py:972` | **KILLED** | 1.031s |
| `m3-alter_return` | `alter_return` | `src/click/core.py:993` | **KILLED** | 1.0s |
| `m4-flip_boolean` | `flip_boolean` | `src/click/core.py:959` | **KILLED** | 0.937s |
| `m5-boundary_shift` | `boundary_shift` | `src/click/core.py:991` | **KILLED** | 0.922s |
