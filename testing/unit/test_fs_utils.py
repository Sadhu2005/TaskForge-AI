"""Unit tests for backend.core.fs_utils (LF writer, CRLF detection, atomic JSON)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from backend.core.fs_utils import (
    assert_no_crlf,
    has_crlf,
    normalize_lf,
    read_json,
    write_json_atomic,
    write_lf_text,
)


def test_normalize_lf_converts_crlf_and_cr() -> None:
    assert normalize_lf("a\r\nb\rc\n") == "a\nb\nc\n"


def test_write_lf_text_always_writes_lf_bytes(tmp_path: Path) -> None:
    target = tmp_path / "nested" / "solve.sh"
    write_lf_text(target, "#!/usr/bin/env bash\r\nset -euo pipefail\r\necho ok\r\n", executable=True)

    raw = target.read_bytes()
    assert b"\r\n" not in raw
    assert raw.startswith(b"#!/usr/bin/env bash\n")
    assert not has_crlf(target)


def test_has_crlf_and_assert_no_crlf_detect_windows_endings(tmp_path: Path) -> None:
    bad = tmp_path / "bad.sh"
    bad.write_bytes(b"#!/bin/bash\r\necho hi\r\n")
    good = tmp_path / "good.sh"
    good.write_bytes(b"#!/bin/bash\necho hi\n")

    assert has_crlf(bad) is True
    assert has_crlf(good) is False
    with pytest.raises(ValueError, match="CRLF"):
        assert_no_crlf(tmp_path)


def test_write_json_atomic_and_read_json_roundtrip(tmp_path: Path) -> None:
    out = tmp_path / "report.json"
    payload = {"reward": 1.0, "tasks": ["t1", "t2"]}
    write_json_atomic(out, payload)

    assert b"\r\n" not in out.read_bytes()
    assert read_json(out) == payload
    assert json.loads(out.read_text(encoding="utf-8")) == payload
