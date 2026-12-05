"""RepoAdapter registry for TaskForge-AI."""

from __future__ import annotations

from backend.core.adapters.base import RepoAdapter
from backend.core.adapters.click_adapter import ClickPythonAdapter
from backend.core.adapters.jsoncpp_adapter import JsonCppAdapter
from backend.core.adapters.zod_adapter import ZodAdapter

ADAPTER_REGISTRY: dict[str, type[RepoAdapter]] = {
    "pallets/click": ClickPythonAdapter,
    "colinhacks/zod": ZodAdapter,
    "open-source-parsers/jsoncpp": JsonCppAdapter,
}


def list_adapters() -> list[str]:
    """Return sorted names of registered repository adapters."""
    return sorted(ADAPTER_REGISTRY.keys())


def get_adapter(repo_name: str, **kwargs) -> RepoAdapter:
    """Instantiate the registered RepoAdapter for ``repo_name``."""
    cls = ADAPTER_REGISTRY.get(repo_name)
    if cls is None:
        supported = ", ".join(list_adapters())
        raise ValueError(f"Unsupported repository '{repo_name}'. Supported: {supported}")
    return cls(**kwargs)
