"""Backend unit tests for provider-agnostic LLMClient, replay cache, retries, and R14 telemetry."""

from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from backend.core.config import LLMConfig
from backend.services.llm_cache import CacheEntry, LLMCache
from backend.services.llm_client import LLMClient, LLMClientError


class _FakeCompletions:
    def __init__(self, responses: list[str | Exception]) -> None:
        self._responses = list(responses)
        self.calls = 0

    def create(self, **kwargs):
        self.calls += 1
        nxt = self._responses.pop(0)
        if isinstance(nxt, Exception):
            raise nxt
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=nxt))],
            usage=SimpleNamespace(prompt_tokens=100, completion_tokens=50),
        )


def _make_fake_sdk(responses: list[str | Exception]):
    completions = _FakeCompletions(responses)
    return SimpleNamespace(chat=SimpleNamespace(completions=completions)), completions


def test_llm_client_caches_response_and_logs_telemetry(tmp_path: Path) -> None:
    sdk, completions = _make_fake_sdk(['```json\n{"proposals": [1, 2]}\n```'])
    cache = LLMCache(tmp_path / "cache")
    telemetry_path = tmp_path / "telemetry.jsonl"
    client = LLMClient(
        config=LLMConfig(provider="openai", model="gpt-4o-mini", api_key="sk-test"),
        cache=cache,
        telemetry_path=telemetry_path,
        client_override=sdk,
    )

    first = client.complete_json("ideate", "system prompt", "user prompt")
    second = client.complete_json("ideate", "system prompt", "user prompt")

    assert first == {"proposals": [1, 2]}
    assert second == {"proposals": [1, 2]}
    assert completions.calls == 1  # second call served from SHA-256 disk cache
    lines = telemetry_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2
    assert '"cache_hit": false' in lines[0]
    assert '"cache_hit": true' in lines[1]


def test_llm_client_retries_transient_error_then_succeeds(tmp_path: Path) -> None:
    sdk, completions = _make_fake_sdk([RuntimeError("429 rate limit"), '{"status": "ok"}'])
    client = LLMClient(
        config=LLMConfig(provider="openrouter", model="claude-3.7-sonnet", api_key="sk-or-test", max_retries=2),
        cache=LLMCache(tmp_path / "cache"),
        telemetry_path=tmp_path / "telemetry.jsonl",
        client_override=sdk,
        sleep_fn=lambda _: None,
    )
    out = client.complete_json("synth", "sys", "usr")
    assert out == {"status": "ok"}
    assert completions.calls == 2


def test_llm_client_replay_mode_raises_on_cache_miss_without_network(tmp_path: Path) -> None:
    client = LLMClient(
        config=LLMConfig(provider="openai", model="gpt-4o", api_key=""),
        cache=LLMCache(tmp_path / "cache"),
        telemetry_path=tmp_path / "telemetry.jsonl",
        replay_mode=True,
    )
    with pytest.raises(LLMClientError, match="Cache miss in replay mode"):
        client.complete_json("spec", "sys", "missing prompt")


def test_llm_client_cache_hit_logs_cached_entry_provenance(tmp_path: Path) -> None:
    cache = LLMCache(tmp_path / "cache")
    key = LLMCache.compute_key(
        stage="ideate",
        model="gpt-4o-mini",
        system_prompt="sys",
        user_prompt="usr",
        temperature=0.0,
    )
    cache.put(
        CacheEntry(
            key=key,
            stage="ideate",
            provider="cursor-agent-replay",
            model="gpt-4o-mini",
            response_text='{"ok": true}',
            prompt_tokens=123,
            completion_tokens=45,
        )
    )
    telemetry_path = tmp_path / "telemetry.jsonl"
    client = LLMClient(
        config=LLMConfig(provider="openai", model="gpt-4o-mini", api_key=""),
        cache=cache,
        telemetry_path=telemetry_path,
        replay_mode=True,
    )
    out = client.complete_json("ideate", "sys", "usr")
    assert out == {"ok": True}
    record = json.loads(telemetry_path.read_text(encoding="utf-8").strip())
    assert record["provider"] == "cursor-agent-replay"
    assert record["model"] == "gpt-4o-mini"
    assert record["cache_hit"] is True
    assert record["prompt_tokens"] == 123
    assert record["completion_tokens"] == 45
