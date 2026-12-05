"""Cross-platform LF-enforced filesystem helpers for Harbor task generation."""

from __future__ import annotations

import json
import os
import stat
import tempfile
from pathlib import Path
from typing import Any

LF_CHECK_EXTENSIONS = frozenset({".sh", ".diff", ".patch", ".toml", ".py", ".json", ".md"})


def normalize_lf(content: str) -> str:
    """Normalize any CRLF or CR line endings to strict LF (``\\n``)."""
    return content.replace("\r\n", "\n").replace("\r", "\n")


def write_lf_text(path: Path | str, content: str, *, executable: bool = False) -> Path:
    """Write UTF-8 text using strict LF line endings, creating parent dirs as needed."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    normalized = normalize_lf(content)
    dest.write_bytes(normalized.encode("utf-8"))
    if executable:
        try:
            mode = dest.stat().st_mode
            dest.chmod(mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        except OSError:
            pass
    return dest


def write_json_atomic(path: Path | str, data: Any, *, indent: int = 2) -> Path:
    """Atomically write LF-normalized JSON with trailing newline."""
    dest = Path(path)
    dest.parent.mkdir(parents=True, exist_ok=True)
    payload = normalize_lf(json.dumps(data, indent=indent, ensure_ascii=False) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(dir=str(dest.parent), prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
        os.replace(tmp_name, dest)
    except Exception:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)
        raise
    return dest


def read_json(path: Path | str) -> Any:
    """Read UTF-8 JSON file."""
    return json.loads(Path(path).read_text(encoding="utf-8"))


def has_crlf(path: Path | str) -> bool:
    """Return True if a file contains Windows CRLF bytes."""
    return b"\r\n" in Path(path).read_bytes()


def assert_no_crlf(root: Path | str) -> list[Path]:
    """Scan ``root`` recursively and raise ``ValueError`` if any text artifact has CRLF."""
    base = Path(root)
    checked: list[Path] = []
    offenders: list[Path] = []
    files = [base] if base.is_file() else sorted(p for p in base.rglob("*") if p.is_file())
    for item in files:
        if item.suffix.lower() in LF_CHECK_EXTENSIONS or item.name == "Dockerfile":
            checked.append(item)
            if has_crlf(item):
                offenders.append(item)
    if offenders:
        formatted = ", ".join(str(p) for p in offenders)
        raise ValueError(f"CRLF line endings detected (LF required): {formatted}")
    return checked
