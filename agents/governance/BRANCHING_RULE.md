# Branching Rule — TaskForge-AI

## Rule

Every new feature, bug fix, or change must be developed on its own feature branch. **Direct commits to `main` are prohibited.**

## Branch Naming Convention (Standardized)

Use the following format for all branches:

```
<type>/<scope>-<short-description>
```

### Types

| Type | Purpose | Example |
|------|---------|---------|
| `feature` | New feature or capability | `feature/api-user-auth` |
| `fix` | Bug fix | `fix/login-timeout-handling` |
| `refactor` | Code refactoring (no behavior change) | `refactor/api-response-parser` |
| `docs` | Documentation changes | `docs/api-versioning-guide` |
| `test` | Test additions or changes | `test/backend-unit-tests` |
| `chore` | Maintenance, config, dependencies | `chore/update-deps` |
| `security` | Security-related changes | `security/fix-api-token-validation` |

### Scope

The scope indicates the area of the codebase affected. Use short, lowercase, hyphen-separated identifiers:

| Scope | Area |
|-------|------|
| `api` | Backend API layer |
| `backend` | Backend core logic |
| `frontend` | Frontend UI/UX |
| `testing` | Test suite |
| `docs` | Documentation |
| `config` | Configuration files |
| `ci` | CI/CD pipelines |
| `agents` | Agent skills & governance |
| `harbor` | Harbor task packages |

### Short Description

- Lowercase, hyphen-separated, max 4 words
- No special characters except hyphens
- Descriptive but concise

### Examples

| Good Branch Name | Bad Branch Name | Reason |
|------------------|-----------------|--------|
| `feature/api-user-login` | `feature/userlogin` | Missing scope, unclear area |
| `fix/backend-test-timeout` | `fix/timeout` | Missing scope |
| `refactor/api-response-parser` | `refactor/everything` | Not descriptive |
| `docs/api-versioning-guide` | `docs/readme` | Too vague |

## Workflow

1. Ensure you are on `main` and it is up to date: `git checkout main && git pull`
2. Create a new branch: `git checkout -b <type>/<scope>-<description>`
3. Implement the feature with tests
4. Run all tests: they must all pass
5. Commit changes: `git add . && git commit -m "<type>(<scope>): <description>"`
6. Push branch: `git push origin <type>/<scope>-<description>`
7. Open a pull request against `main`
8. After approval and merge, delete the feature branch

## Commit Message Convention

Follow the same pattern as branch names:

```
<type>(<scope>): <short-description>
```

Example: `feat(api): add user login endpoint`

## Protection

- `main` branch is protected
- PR requires review before merge
- CI must pass (all tests + file size check) before merge
