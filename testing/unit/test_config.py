"""Unit tests for backend.core.config environment-driven configuration."""

from __future__ import annotations

from pathlib import Path

from backend.core.config import (
    CLICK_BASE_COMMIT,
    CLICK_RELEASE_TAG,
    PipelineConfig,
    load_config,
)


def test_default_config_locks_click_8_5_1() -> None:
    cfg = load_config(env={})
    assert cfg.repo_name == "pallets/click"
    assert cfg.release_tag == CLICK_RELEASE_TAG == "8.5.1"
    assert cfg.base_commit == CLICK_BASE_COMMIT == "cf19179e8e2fd54c601378cec9e0d21bb12b6fb1"
    assert cfg.llm.temperature == 0.0
    assert cfg.max_repair_attempts == 3
    assert cfg.mutation_kill_threshold == 0.80


def test_provider_agnostic_env_resolution() -> None:
    cfg = load_config(
        env={
            "TASKFORGE_LLM_PROVIDER": "openrouter",
            "OPENROUTER_API_KEY": "sk-or-test-key",
            "TASKFORGE_LLM_MODEL": "openai/gpt-4o-mini",
            "TASKFORGE_LLM_BASE_URL": "https://openrouter.ai/api/v1",
            "TASKFORGE_REPLAY": "true",
            "TASKFORGE_MAX_REPAIR_ATTEMPTS": "2",
        }
    )
    assert cfg.llm.provider == "openrouter"
    assert cfg.llm.api_key == "sk-or-test-key"
    assert cfg.llm.model == "openai/gpt-4o-mini"
    assert cfg.llm.base_url == "https://openrouter.ai/api/v1"
    assert cfg.replay_mode is True
    assert cfg.max_repair_attempts == 2


def test_ollama_provider_defaults_to_local_base_url_without_key() -> None:
    cfg = load_config(env={"TASKFORGE_LLM_PROVIDER": "ollama", "TASKFORGE_LLM_MODEL": "qwen2.5-coder:14b"})
    assert cfg.llm.provider == "ollama"
    assert cfg.llm.base_url == "http://localhost:11434/v1"
    assert cfg.llm.api_key == "ollama"
    assert isinstance(cfg, PipelineConfig)
    assert isinstance(cfg.tasks_dir, Path)
