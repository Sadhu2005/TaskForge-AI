"""Environment-driven configuration for the TaskForge-AI pipeline."""

from __future__ import annotations

import os
from collections.abc import Mapping
from pathlib import Path

from dotenv import load_dotenv
from pydantic import BaseModel, Field

CLICK_REPO_NAME = "pallets/click"
CLICK_REPO_URL = "https://github.com/pallets/click.git"
CLICK_RELEASE_TAG = "8.5.1"
CLICK_BASE_COMMIT = "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
CLICK_LICENSE = "BSD-3-Clause"

PROVIDER_DEFAULTS: dict[str, tuple[str | None, str, str]] = {
    "openai": (None, "OPENAI_API_KEY", "gpt-4o-mini"),
    "openrouter": ("https://openrouter.ai/api/v1", "OPENROUTER_API_KEY", "openai/gpt-4o-mini"),
    "gemini": ("https://generativelanguage.googleapis.com/v1beta/openai/", "GEMINI_API_KEY", "gemini-2.5-flash"),
    "anthropic": ("https://api.anthropic.com/v1/", "ANTHROPIC_API_KEY", "claude-sonnet-4-5"),
    "ollama": ("http://localhost:11434/v1", "", "qwen2.5-coder:14b"),
}


class LLMConfig(BaseModel):
    """Provider-agnostic OpenAI-compatible LLM configuration."""

    provider: str = "openai"
    model: str = "gpt-4o-mini"
    api_key: str = ""
    base_url: str | None = None
    temperature: float = 0.0
    timeout_sec: float = 120.0
    max_retries: int = 3


class PipelineConfig(BaseModel):
    """Top-level TaskForge-AI configuration."""

    project_root: Path = Field(default_factory=lambda: Path.cwd().resolve())
    repo_name: str = CLICK_REPO_NAME
    repo_url: str = CLICK_REPO_URL
    release_tag: str = CLICK_RELEASE_TAG
    base_commit: str = CLICK_BASE_COMMIT
    license_id: str = CLICK_LICENSE
    llm: LLMConfig = Field(default_factory=LLMConfig)
    replay_mode: bool = False
    dry_run: bool = False
    max_repair_attempts: int = 3
    stability_runs: int = 3
    mutation_kill_threshold: float = 0.80
    harbor_timeout_sec: int = 600
    harbor_executable: str | None = None
    templates_dir: Path = Field(default_factory=lambda: Path("TEMPLATES"))
    tasks_dir: Path = Field(default_factory=lambda: Path("tasks"))
    cache_dir: Path = Field(default_factory=lambda: Path("cache/llm"))
    worktrees_dir: Path = Field(default_factory=lambda: Path(".worktrees"))
    outputs_dir: Path = Field(default_factory=lambda: Path("outputs"))
    evidence_dir: Path = Field(default_factory=lambda: Path("evidence"))
    repo_cache_dir: Path = Field(default_factory=lambda: Path(".tmp/click-repo"))
    telemetry_path: Path = Field(default_factory=lambda: Path("outputs/llm_telemetry.jsonl"))


def _parse_bool(value: str | None, default: bool = False) -> bool:
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def load_config(
    *,
    project_root: Path | None = None,
    env: Mapping[str, str] | None = None,
    load_dotenv_file: bool = True,
) -> PipelineConfig:
    """Load PipelineConfig from environment variables with sensible Track 1 defaults."""
    if env is None and load_dotenv_file:
        load_dotenv(override=False)
    environ = env if env is not None else os.environ

    root = (project_root or Path.cwd()).resolve()
    provider = environ.get("TASKFORGE_LLM_PROVIDER", "openai").strip().lower() or "openai"
    default_url, default_key_env, default_model = PROVIDER_DEFAULTS.get(
        provider, (None, "LLM_API_KEY", "gpt-4o-mini")
    )

    api_key = environ.get("TASKFORGE_LLM_API_KEY") or environ.get("LLM_API_KEY") or ""
    if not api_key and default_key_env:
        api_key = environ.get(default_key_env, "")
    if provider == "ollama" and not api_key:
        api_key = "ollama"

    base_url = environ.get("TASKFORGE_LLM_BASE_URL") or environ.get("LLM_BASE_URL") or default_url
    model = environ.get("TASKFORGE_LLM_MODEL") or environ.get("LLM_MODEL") or default_model

    llm_cfg = LLMConfig(
        provider=provider,
        model=model,
        api_key=api_key,
        base_url=base_url,
        temperature=float(environ.get("TASKFORGE_LLM_TEMPERATURE", "0.0")),
        timeout_sec=float(environ.get("TASKFORGE_LLM_TIMEOUT_SEC", "120.0")),
        max_retries=int(environ.get("TASKFORGE_LLM_MAX_RETRIES", "3")),
    )

    return PipelineConfig(
        project_root=root,
        repo_name=environ.get("TASKFORGE_REPO_NAME", CLICK_REPO_NAME),
        repo_url=environ.get("TASKFORGE_REPO_URL", CLICK_REPO_URL),
        release_tag=environ.get("TASKFORGE_RELEASE_TAG", CLICK_RELEASE_TAG),
        base_commit=environ.get("TASKFORGE_BASE_COMMIT", CLICK_BASE_COMMIT),
        license_id=environ.get("TASKFORGE_LICENSE", CLICK_LICENSE),
        llm=llm_cfg,
        replay_mode=_parse_bool(environ.get("TASKFORGE_REPLAY"), False),
        dry_run=_parse_bool(environ.get("TASKFORGE_DRY_RUN"), False),
        max_repair_attempts=int(environ.get("TASKFORGE_MAX_REPAIR_ATTEMPTS", "3")),
        stability_runs=int(environ.get("TASKFORGE_STABILITY_RUNS", "3")),
        mutation_kill_threshold=float(environ.get("TASKFORGE_MUTATION_THRESHOLD", "0.80")),
        harbor_timeout_sec=int(environ.get("TASKFORGE_HARBOR_TIMEOUT_SEC", "600")),
        harbor_executable=environ.get("TASKFORGE_HARBOR_BIN") or None,
        templates_dir=root / environ.get("TASKFORGE_TEMPLATES_DIR", "TEMPLATES"),
        tasks_dir=root / environ.get("TASKFORGE_TASKS_DIR", "tasks"),
        cache_dir=root / environ.get("TASKFORGE_CACHE_DIR", "cache/llm"),
        worktrees_dir=root / environ.get("TASKFORGE_WORKTREES_DIR", ".worktrees"),
        outputs_dir=root / environ.get("TASKFORGE_OUTPUTS_DIR", "outputs"),
        evidence_dir=root / environ.get("TASKFORGE_EVIDENCE_DIR", "evidence"),
        repo_cache_dir=root / environ.get("TASKFORGE_REPO_CACHE_DIR", ".tmp/click-repo"),
        telemetry_path=root / environ.get("TASKFORGE_TELEMETRY_PATH", "outputs/llm_telemetry.jsonl"),
    )
