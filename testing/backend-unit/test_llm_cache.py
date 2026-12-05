"""Backend unit tests for backend.services.llm_cache SHA-256 deterministic replay cache."""

from __future__ import annotations

from pathlib import Path

from backend.services.llm_cache import CacheEntry, LLMCache


def test_cache_key_is_deterministic_for_identical_requests() -> None:
    k1 = LLMCache.compute_key(
        stage="ideate",
        model="gpt-4o",
        system_prompt="sys",
        user_prompt="user",
        temperature=0.0,
    )
    k2 = LLMCache.compute_key(
        stage="ideate",
        model="gpt-4o",
        system_prompt="sys",
        user_prompt="user",
        temperature=0.0,
    )
    k3 = LLMCache.compute_key(
        stage="ideate",
        model="gpt-4o",
        system_prompt="sys",
        user_prompt="different",
        temperature=0.0,
    )
    assert k1 == k2
    assert len(k1) == 64
    assert k1 != k3


def test_cache_put_get_and_replay_roundtrip(tmp_path: Path) -> None:
    cache = LLMCache(cache_dir=tmp_path)
    key = LLMCache.compute_key("spec", "gpt-4o", "sys", "usr", 0.0)
    assert cache.get(key) is None

    entry = CacheEntry(
        key=key,
        stage="spec",
        provider="openai",
        model="gpt-4o",
        response_text='{"ok": true}',
        prompt_tokens=120,
        completion_tokens=45,
    )
    cache.put(entry)
    loaded = cache.get(key)
    assert loaded is not None
    assert loaded.response_text == '{"ok": true}'
    assert loaded.prompt_tokens == 120
    assert loaded.completion_tokens == 45
    assert cache.list_entries()[0].key == key
