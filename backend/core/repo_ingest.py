"""Stage 1 Repository Ingestion: clean clone/checkout, dirty guard, AST map, baseline pytest."""

from __future__ import annotations

import subprocess
from pathlib import Path

from backend.core.adapters.base import RepoAdapter
from backend.core.ast_mapper import collect_existing_symbols, scan_python_package
from backend.core.models import RepoContext


class RepoIngestError(RuntimeError):
    """Raised when repository cloning, checkout, cleanliness check, or baseline tests fail."""


def _run_git(args: list[str], cwd: Path | None = None) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=str(cwd) if cwd else None,
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        raise RepoIngestError(f"git {' '.join(args)} failed: {proc.stderr.strip() or proc.stdout.strip()}")
    return proc.stdout.strip()


def ensure_clean_checkout(repo_url: str, base_commit: str, checkout_dir: Path) -> Path:
    """Clone ``repo_url`` if missing, reject dirty state, and detach HEAD at ``base_commit``."""
    dest = Path(checkout_dir).resolve()
    if not (dest / ".git").exists():
        dest.parent.mkdir(parents=True, exist_ok=True)
        _run_git(["clone", repo_url, str(dest)])
    else:
        status = _run_git(["status", "--porcelain"], cwd=dest)
        if status:
            raise RepoIngestError(
                f"Target repository checkout at {dest} is dirty; clean or remove it before ingesting."
            )

    current_sha = _run_git(["rev-parse", "HEAD"], cwd=dest)
    if current_sha != base_commit:
        try:
            _run_git(["checkout", "--detach", base_commit], cwd=dest)
        except RepoIngestError:
            _run_git(["fetch", "--all", "--tags"], cwd=dest)
            _run_git(["checkout", "--detach", base_commit], cwd=dest)

    verified_sha = _run_git(["rev-parse", "HEAD"], cwd=dest)
    if verified_sha != base_commit:
        raise RepoIngestError(f"Expected HEAD {base_commit}, got {verified_sha}")
    return dest


def read_recent_commit_subjects(repo_path: Path, limit: int = 80) -> list[str]:
    """Read recent commit subjects for upstream novelty context."""
    raw = _run_git(["log", f"-n{limit}", "--pretty=format:%s"], cwd=repo_path)
    return [line.strip() for line in raw.splitlines() if line.strip()]


def ingest_repository(
    adapter: RepoAdapter,
    checkout_dir: Path | str,
    *,
    run_tests: bool = True,
) -> RepoContext:
    """Ingest target repo at locked base_commit, map Python AST surface, and verify baseline."""
    local_repo = ensure_clean_checkout(adapter.repo_url, adapter.base_commit, Path(checkout_dir))
    source_root = adapter.source_root(local_repo)
    symbols = scan_python_package(source_root)
    existing_symbols = collect_existing_symbols(symbols)
    pass_to_pass = adapter.discover_pass_to_pass_tests(local_repo)
    recent_subjects = read_recent_commit_subjects(local_repo)

    passed_count = 0
    duration_sec = 0.0
    if run_tests:
        ok, passed_count, duration_sec, output = adapter.run_baseline_tests(local_repo, pass_to_pass)
        if not ok:
            raise RepoIngestError(
                f"Baseline tests failed on {adapter.repo_name}@{adapter.base_commit}:\n{output[-1500:]}"
            )

    return RepoContext(
        repo_name=adapter.repo_name,
        repo_url=adapter.repo_url,
        base_commit=adapter.base_commit,
        release_tag=adapter.release_tag,
        license_id=adapter.license_id,
        local_path=str(local_repo),
        pass_to_pass_tests=pass_to_pass,
        symbols=symbols,
        existing_symbol_names=existing_symbols,
        recent_commit_subjects=recent_subjects,
        baseline_passed_count=passed_count,
        baseline_duration_sec=duration_sec,
    )
