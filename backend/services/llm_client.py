"""Provider-agnostic OpenAI-compatible LLM client with replay cache and R14 telemetry."""

from __future__ import annotations

import json
import re
import time
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from backend.core.config import LLMConfig
from backend.core.fs_utils import normalize_lf
from backend.services.llm_cache import CacheEntry, LLMCache

JSON_FENCE_RE = re.compile(r"```(?:json)?\s*(.*?)\s*```", re.DOTALL | re.IGNORECASE)


class LLMClientError(RuntimeError):
    """Raised when an LLM call fails, hits a replay cache miss, or returns unparseable JSON."""


def extract_json_payload(raw_text: str) -> Any:
    """Parse JSON from plain or markdown-fenced LLM output."""
    text = raw_text.strip()
    match = JSON_FENCE_RE.search(text)
    if match:
        text = match.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        # Fallback: extract outermost JSON object or array
        start_obj, end_obj = text.find("{"), text.rfind("}")
        start_arr, end_arr = text.find("["), text.rfind("]")
        candidates: list[str] = []
        if 0 <= start_obj < end_obj:
            candidates.append(text[start_obj : end_obj + 1])
        if 0 <= start_arr < end_arr:
            candidates.append(text[start_arr : end_arr + 1])
        for cand in candidates:
            try:
                return json.loads(cand)
            except json.JSONDecodeError:
                continue
        raise LLMClientError(f"Failed to parse JSON from LLM output: {exc}") from exc


class LLMClient:
    """OpenAI-compatible client supporting OpenAI, OpenRouter, Gemini, Anthropic, and Ollama."""

    def __init__(
        self,
        config: LLMConfig,
        cache: LLMCache | None = None,
        telemetry_path: Path | str | None = None,
        *,
        replay_mode: bool = False,
        client_override: Any | None = None,
        sleep_fn: Callable[[float], None] = time.sleep,
    ) -> None:
        self.config = config
        self.cache = cache
        self.telemetry_path = Path(telemetry_path) if telemetry_path else None
        self.replay_mode = replay_mode
        self._client = client_override
        self._sleep = sleep_fn

    def _get_sdk_client(self) -> Any:
        if self._client is not None:
            return self._client
        if not self.config.api_key:
            raise LLMClientError(
                f"No API key configured for provider '{self.config.provider}'. "
                "Set TASKFORGE_LLM_API_KEY (or provider env var) or enable --replay mode."
            )
        from openai import OpenAI

        kwargs: dict[str, Any] = {
            "api_key": self.config.api_key,
            "timeout": self.config.timeout_sec,
        }
        if self.config.base_url:
            kwargs["base_url"] = self.config.base_url
        self._client = OpenAI(**kwargs)
        return self._client

    def _log_telemetry(
        self,
        *,
        stage: str,
        cache_hit: bool,
        prompt_tokens: int,
        completion_tokens: int,
        duration_sec: float,
        provider: str | None = None,
        model: str | None = None,
    ) -> None:
        if not self.telemetry_path:
            return
        self.telemetry_path.parent.mkdir(parents=True, exist_ok=True)
        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "stage": stage,
            "provider": provider or self.config.provider,
            "model": model or self.config.model,
            "cache_hit": cache_hit,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "duration_sec": round(duration_sec, 4),
        }
        line = normalize_lf(json.dumps(record, ensure_ascii=False) + "\n")
        with self.telemetry_path.open("ab") as handle:
            handle.write(line.encode("utf-8"))

    def complete_text(
        self,
        stage: str,
        system_prompt: str,
        user_prompt: str,
        *,
        cache_key_override: str | None = None,
    ) -> str:
        """Complete a prompt with deterministic SHA-256 caching, exponential backoff, and telemetry."""
        start = time.monotonic()
        key = cache_key_override or LLMCache.compute_key(
            stage=stage,
            model=self.config.model,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=self.config.temperature,
        )

        if self.cache is not None:
            cached = self.cache.get(key)
            if cached is not None:
                self._log_telemetry(
                    stage=stage,
                    cache_hit=True,
                    prompt_tokens=cached.prompt_tokens,
                    completion_tokens=cached.completion_tokens,
                    duration_sec=time.monotonic() - start,
                    provider=cached.provider,
                    model=cached.model,
                )
                return cached.response_text
            if self.replay_mode:
                raise LLMClientError(f"Cache miss in replay mode for stage='{stage}' key={key[:12]}")

        sdk = self._get_sdk_client()
        last_err: Exception | None = None
        attempts = max(1, self.config.max_retries + 1)
        for attempt in range(attempts):
            try:
                response = sdk.chat.completions.create(
                    model=self.config.model,
                    temperature=self.config.temperature,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                )
                text = (response.choices[0].message.content or "").strip()
                usage = getattr(response, "usage", None)
                prompt_tokens = int(getattr(usage, "prompt_tokens", 0) or 0)
                completion_tokens = int(getattr(usage, "completion_tokens", 0) or 0)

                if self.cache is not None:
                    self.cache.put(
                        CacheEntry(
                            key=key,
                            stage=stage,
                            provider=self.config.provider,
                            model=self.config.model,
                            response_text=text,
                            prompt_tokens=prompt_tokens,
                            completion_tokens=completion_tokens,
                        )
                    )
                self._log_telemetry(
                    stage=stage,
                    cache_hit=False,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    duration_sec=time.monotonic() - start,
                )
                return text
            except Exception as exc:  # noqa: BLE001
                last_err = exc
                if attempt < attempts - 1:
                    self._sleep(min(2.0**attempt, 8.0))

        raise LLMClientError(f"LLM request failed after {attempts} attempts: {last_err}") from last_err

    def complete_json(
        self,
        stage: str,
        system_prompt: str,
        user_prompt: str,
        *,
        cache_key_override: str | None = None,
    ) -> Any:
        """Complete a prompt and parse structured JSON."""
        raw = self.complete_text(
            stage=stage,
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            cache_key_override=cache_key_override,
        )
        return extract_json_payload(raw)
