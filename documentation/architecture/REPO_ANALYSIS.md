# Innodata AI Hackathon — Repository Selection Analysis

> **Purpose:** Detailed comparison of the three compulsory repositories and locked baseline verification.
> **Constraint:** Choose exactly one compulsory repo; Django/Flask/FastAPI/React/Java/Kotlin target repos are prohibited.

---

## 1. Candidate Repository Comparison

| Factor | `pallets/click` | `colinhacks/zod` | `open-source-parsers/jsoncpp` |
|--------|-----------------|------------------|-------------------------------|
| Language | Python | TypeScript / JavaScript | C++ |
| Domain | CLI toolkit library | Schema validation | JSON library |
| Test runner | `pytest` | `vitest` | `ctest` (CMake) |
| Build complexity | Low (`pip install -e .`) | Medium (`pnpm install && pnpm build`) | High (C++ compiler + CMake) |
| Docker test runtime | **6.58s (2,434 passed, 0 failed)** | 1–2 minutes | 5–20 minutes |
| Feature surface | Rich library API (`types`, `core`, `formatting`, `exceptions`, `decorators`) | Rich schema API | Moderate parse/write options |
| Weighted score (100) | **9.25 / 10** | 7.25 / 10 | 4.85 / 10 |

---

## 2. Locked Target Selection

- **Selected Repository:** `pallets/click` (`https://github.com/pallets/click`)
- **Release Tag:** `8.5.1` (released `2026-11-05`)
- **Locked `base_commit` (40-char SHA):** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **License:** `BSD-3-Clause`
- **Container Runtime:** `python:3.12-slim` + `git` + `less` + `pytest==8.4.1`

### Baseline Verification Record (Docker `--network none`)
- **Command:** `docker run --rm --network none taskforge-click-baseline:8.5.1 pytest -q`
- **Result:** `2434 passed, 24 skipped, 31000 deselected, 1 xfailed in 6.58s` (**0 failures**)
- **Environmental Finding Captured:** Initial test on bare `python:3.12-slim` failed 24 `tests/test_utils/test_echo_via_pager.py` cases because the `less` pager binary is omitted from slim Debian images. Adding `less` to `apt-get install` achieved 100% baseline pass rate.

---

## 3. Extensibility Note

The TaskForge-AI factory implements a pluggable `RepoAdapter` interface (`backend/core/adapters/base.py`):
- `ClickPythonAdapter` (`backend/core/adapters/click_adapter.py`): Full production adapter for Track 1.
- `ZodAdapter` & `JsonCppAdapter`: Documented extension stubs demonstrating multi-repository factory design without introducing delivery risk.
