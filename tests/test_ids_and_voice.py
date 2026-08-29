from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))
sys.path.insert(0, str(ROOT / "services" / "twin-engine"))

from app.ids import artifact_sid, span_sid
from app.main import CORS_ORIGIN_REGEX
from app.providers.voice import prepare_tts_text


def test_artifact_sid_deterministic():
    a = artifact_sid("notebooks/Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb")
    b = artifact_sid("notebooks/Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb")
    assert a == b
    assert len(a) == 40
    assert a != artifact_sid("notebooks/Assessment.ipynb")


def test_span_sid_uses_locator_kind_seq():
    art = artifact_sid("notebooks/Lab2.ipynb")
    s1 = span_sid(art, {"file": "Lab2.ipynb", "cell_index": 3}, "code", 3)
    s2 = span_sid(art, {"file": "Lab2.ipynb", "cell_index": 3}, "code", 3)
    s3 = span_sid(art, {"file": "Lab2.ipynb", "cell_index": 4}, "code", 4)
    assert s1 == s2
    assert s1 != s3


def test_tts_clip_false_never_shortens():
    long_text = "word " * 400  # well past the old ~520 char tutor heuristic
    assert len(long_text) > 520
    assert prepare_tts_text(long_text, clip=False) == long_text
    assert prepare_tts_text(long_text, clip=False, limit=10) == long_text
    clipped = prepare_tts_text(long_text, clip=True, limit=40)
    assert clipped == long_text[:40]
    assert len(clipped) == 40


def test_cors_regex_allows_modal_and_localhost():
    import re

    rx = re.compile(CORS_ORIGIN_REGEX)
    assert rx.fullmatch("https://anomaly-twin-academy-web-foo.modal.run")
    assert rx.fullmatch("http://localhost:3000")
    assert rx.fullmatch("http://127.0.0.1:8000")
    assert not rx.fullmatch("https://evil.example")
