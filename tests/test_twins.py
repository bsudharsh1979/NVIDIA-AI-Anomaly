from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "services" / "twin-engine"))
sys.path.insert(0, str(ROOT / "services" / "api"))

from twin_engine import PRESETS, TwinControls, run_twin
from twin_engine.state import EvidenceType


def test_all_presets_finite():
    for tid, params in PRESETS.items():
        state = run_twin(TwinControls(scenario=tid, params=params))
        assert state.evidence_type == EvidenceType.SIMULATED_RESULT
        for k, v in state.metrics.items():
            assert v == v and v not in (float("inf"), float("-inf")), (tid, k, v)
            if "util" in k:
                assert 0 <= v <= 1.5


def test_zero_decode_analog_zero_anomalies():
    s = run_twin(TwinControls(scenario="class-imbalance", params={"n_normal": 100, "anomaly_rate": 0, "recall": 1, "fpr": 0}))
    assert s.metrics["n_anomaly"] == 0
    assert s.metrics["accuracy"] >= 0.99
    assert s.metrics["always_normal_accuracy"] >= 0.99


def test_no_negative_error_rates():
    s = run_twin(
        TwinControls(
            scenario="threshold-roc",
            params={"threshold": -10, "mse_normal_mean": 0.004, "mse_anomaly_mean": 0.05, "n": 1000, "anomaly_rate": 0.01},
        )
    )
    for k in ("tpr", "fpr", "accuracy", "auc"):
        assert 0 <= s.metrics[k] <= 1
    assert s.metrics["tp"] >= 0 and s.metrics["fp"] >= 0


def test_zero_output_tokens_analog_zero_latent_ok():
    s = run_twin(TwinControls(scenario="autoencoder", params={"latent_dim": 1, "pct_anomalies": 0.001}))
    assert s.metrics["compression_ratio"] > 0


def test_simulation_cannot_be_actual():
    s = run_twin(TwinControls(scenario="gan-detector", params=PRESETS["gan-detector"]))
    dumped = json.loads(s.model_dump_json())
    assert dumped["evidence_type"] != "ACTUAL_RUN"
    assert dumped["evidence_type"] == "SIMULATED_RESULT"


def test_gan_percentile_mismatch_hurts_recall():
    good = run_twin(TwinControls(scenario="gan-detector", params={"pct_anomalies": 0.01, "score_percentile": 1, "score_separation": 0.9}))
    bad = run_twin(TwinControls(scenario="gan-detector", params={"pct_anomalies": 0.2, "score_percentile": 1, "score_separation": 0.9}))
    assert bad.metrics["recall"] <= good.metrics["recall"] + 1e-9


def test_method_compare_no_universal_winner_fields():
    s = run_twin(TwinControls(scenario="method-compare", params={"labels_available": False, "zero_day": True, "non_gaussian": True}))
    assert "recommendation" in s.labels
    assert any("not treat these bars as KDD99" in w.lower() or "ACTUAL_RUN" in w for w in s.warnings)
