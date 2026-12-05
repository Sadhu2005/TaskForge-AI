"""Deterministic SHA-256 disk replay cache for TaskForge-AI LLM calls."""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from pydantic import BaseModel, Field

from backend.core.fs_utils import read_json, write_json_atomic


class CacheEntry(BaseModel):
    """Cached LLM prompt/response record for offline deterministic replay."""

    key: str
    stage: str
    provider: str
    model: str
    response_text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class LLMCache:
    """Content-addressed JSON disk cache keyed by SHA-256 of normalized request payload."""

    def __init__(self, cache_dir: Path | str) -> None:
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def compute_key(
        stage: str,
        model: str,
        system_prompt: str,
        user_prompt: str,
        temperature: float = 0.0,
    ) -> str:
        payload = json.dumps(
            {
                "stage": stage,
                "model": model,
                "system_prompt": system_prompt,
                "user_prompt": user_prompt,
                "temperature": round(float(temperature), 4),
            },
            sort_keys=True,
            ensure_ascii=False,
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _entry_path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.json"

    def get(self, key: str) -> CacheEntry | None:
        path = self._entry_path(key)
        if not path.exists():
            return None
        return CacheEntry.model_validate(read_json(path))

    def put(self, entry: CacheEntry) -> Path:
        return write_json_atomic(self._entry_path(entry.key), entry.model_dump(mode="json"))

    def list_entries(self) -> list[CacheEntry]:
        entries: list[CacheEntry] = []
        for path in sorted(self.cache_dir.glob("*.json")):
            entries.append(CacheEntry.model_validate(read_json(path)))
        return entries
