"""Canonical digital-twin state for Anomaly Twin Academy.

Web UI, charts, tutor explanations, and the Omniverse bridge all consume
the same TwinState. Simulations are educational models — never ACTUAL_RUN.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class EvidenceType(str, Enum):
    COURSE_SOURCE = "COURSE_SOURCE"
    EXPECTED_RESULT = "EXPECTED_RESULT"
    SIMULATED_RESULT = "SIMULATED_RESULT"
    ACTUAL_RUN = "ACTUAL_RUN"
    TUTOR_INTERPRETATION = "TUTOR_INTERPRETATION"
    EXTERNAL_RESEARCH = "EXTERNAL_RESEARCH"


TwinId = Literal[
    "feature-pipeline",
    "class-imbalance",
    "xgboost-gpu",
    "autoencoder",
    "threshold-roc",
    "gan-training",
    "gan-detector",
    "method-compare",
    "latent-clusters",
    "assessment-arena",
    "incident-soc",
    "risk-radar",
]


class TwinState(BaseModel):
    scenario: TwinId
    evidence_type: EvidenceType = EvidenceType.SIMULATED_RESULT
    notes: str = ""
    metrics: dict[str, float] = Field(default_factory=dict)
    series: dict[str, list[float]] = Field(default_factory=dict)
    labels: dict[str, Any] = Field(default_factory=dict)
    warnings: list[str] = Field(default_factory=list)

    @field_validator("metrics")
    @classmethod
    def finite_metrics(cls, v: dict[str, float]) -> dict[str, float]:
        cleaned: dict[str, float] = {}
        for k, raw in v.items():
            try:
                x = float(raw)
            except (TypeError, ValueError):
                continue
            if x != x or x in (float("inf"), float("-inf")):  # NaN/Inf
                continue
            cleaned[k] = x
        return cleaned


class TwinControls(BaseModel):
    scenario: TwinId
    params: dict[str, float | int | str | bool] = Field(default_factory=dict)


def clamp(x: float, lo: float, hi: float) -> float:
    if x != x:
        return lo
    return max(lo, min(hi, x))


def safe_div(n: float, d: float, default: float = 0.0) -> float:
    if d == 0 or d != d:
        return default
    r = n / d
    if r != r or r in (float("inf"), float("-inf")):
        return default
    return r
