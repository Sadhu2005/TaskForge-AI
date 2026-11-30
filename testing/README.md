# Test Suite — TaskForge-AI

## Test Directory Structure

| Directory | Purpose |
|-----------|---------|
| `unit/` | Unit tests — individual functions/modules in isolation |
| `backend-unit/` | Backend-specific unit tests |
| `integration/` | Integration tests — module-to-module communication |
| `functional/` | Functional tests — end-user feature behavior |
| `regression/` | Regression tests — existing functionality still works |
| `e2e/` | End-to-end tests — full system flow |
| `test-data/` | Test fixtures & data |

## Test-First Rule

No implementation step may proceed until **all** test suites pass:

1. Unit tests
2. Backend unit tests
3. Integration tests
4. Functional tests
5. Regression tests
6. E2E tests

**Gate:** All tests pass → proceed to next implementation step.

## Running Tests

See individual test directories for runner instructions.

## Placeholder Test Files

Each test directory contains a `.gitkeep` placeholder and a sample test file to establish the pattern.
