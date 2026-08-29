"""Deterministic content ids. Never use uuid4 for artifacts/spans/notebooks."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def sha1_hex(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def artifact_sid(path: str) -> str:
    return sha1_hex(path.replace("\\", "/"))


def span_sid(artifact_sid_value: str, locator: dict[str, Any], kind: str, seq: int) -> str:
    loc = json.dumps(locator, sort_keys=True, default=str)
    return sha1_hex(f"{artifact_sid_value}:{loc}:{kind}:{seq}")


def content_sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()
