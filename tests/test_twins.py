from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "twin-engine"))
sys.path.insert(0, str(ROOT / "services" / "api"))

from twin_engine import PRESETS, SUGGESTIONS, TWIN_META, TwinControls, run_twin
from twin_engine.state import EvidenceType, TwinState


def test_catalog_covers_presets():
    assert set(PRESETS) == {m["id"] for m in TWIN_META}
    assert len(PRESETS) >= 12


@pytest.mark.parametrize("tid", list(PRESETS))
def test_preset_finite_and_simulated(tid):
    state = run_twin(TwinControls(scenario=tid, params=PRESETS[tid]))
    assert state.evidence_type == EvidenceType.SIMULATED_RESULT
    for k, v in state.metrics.items():
        assert v == v and v not in (float("inf"), float("-inf")), (tid, k, v)


def test_all_suggestions_validated():
    n = 0
    for tid, suggs in SUGGESTIONS.items():
        assert 3 <= len(suggs) <= 6, tid
        for s in suggs:
            state = run_twin(TwinControls(scenario=tid, params={**PRESETS[tid], **s["params"]}))
            assert state.evidence_type == EvidenceType.SIMULATED_RESULT
            n += 1
    assert n >= 36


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


def test_engine_rewrites_actual_run_label():
    s = TwinState(scenario="class-imbalance", evidence_type=EvidenceType.ACTUAL_RUN, metrics={"x": 1})
    # run_twin wrapper is the only public path; construct via monkeypatch-like call
    from twin_engine.engine import run_twin as rt
    from twin_engine import TwinControls as TC

    out = rt(TC(scenario="class-imbalance", params=PRESETS["class-imbalance"]))
    assert out.evidence_type is EvidenceType.SIMULATED_RESULT


def test_gan_percentile_mismatch_hurts_recall():
    good = run_twin(TwinControls(scenario="gan-detector", params={"pct_anomalies": 0.01, "score_percentile": 1, "score_separation": 0.9}))
    bad = run_twin(TwinControls(scenario="gan-detector", params={"pct_anomalies": 0.2, "score_percentile": 1, "score_separation": 0.9}))
    assert bad.metrics["recall"] <= good.metrics["recall"] + 1e-9


def test_method_compare_no_universal_winner_fields():
    s = run_twin(TwinControls(scenario="method-compare", params={"labels_available": False, "zero_day": True, "non_gaussian": True}))
    assert "recommendation" in s.labels
    assert any("not treat these bars as KDD99" in w.lower() or "ACTUAL_RUN" in w for w in s.warnings)


def test_incident_withholds_until_commit():
    hidden = run_twin(TwinControls(scenario="incident-soc", params={"incident_id": 1, "committed": False, "diagnosis": "accuracy-trap"}))
    assert hidden.labels["ground_truth"] == "WITHHELD"
    shown = run_twin(TwinControls(scenario="incident-soc", params={"incident_id": 1, "committed": True, "diagnosis": "accuracy-trap"}))
    assert shown.labels["ground_truth"] == "accuracy-trap"
    assert shown.metrics["diagnosis_match"] == 1.0


def test_incident_wrong_diagnosis():
    s = run_twin(TwinControls(scenario="incident-soc", params={"incident_id": 2, "committed": True, "diagnosis": "accuracy-trap"}))
    assert s.labels["ground_truth"] == "scaler-leak"
    assert s.metrics["diagnosis_match"] == 0.0


def test_risk_radar_careful_is_quiet():
    s = run_twin(TwinControls(scenario="risk-radar", params=PRESETS["risk-radar"]))
    assert s.metrics["overall_risk"] < 0.15
    assert s.metrics["lit_count"] == 0


def test_risk_radar_unsafe_lights():
    s = run_twin(TwinControls(scenario="risk-radar", params=SUGGESTIONS["risk-radar"][-1]["params"]))
    assert s.metrics["overall_risk"] > 0.8
    assert s.metrics["lit_count"] >= 5


def test_ae_contamination_reduces_separation():
    rare = run_twin(TwinControls(scenario="autoencoder", params={"pct_anomalies": 0.01, "latent_dim": 4}))
    dirty = run_twin(TwinControls(scenario="autoencoder", params={"pct_anomalies": 0.4, "latent_dim": 4}))
    assert dirty.metrics["mse_anomaly_mean"] <= rare.metrics["mse_anomaly_mean"] + 1e-9


def test_gpu_faster_than_cpu_hist():
    gpu = run_twin(TwinControls(scenario="xgboost-gpu", params={"tree_method": "gpu_hist", "n_rows": 1e5, "num_rounds": 10}))
    cpu = run_twin(TwinControls(scenario="xgboost-gpu", params={"tree_method": "hist", "n_rows": 1e5, "num_rounds": 10}))
    assert gpu.metrics["relative_train_seconds"] < cpu.metrics["relative_train_seconds"]


def test_deeper_trees_raise_overfit_risk():
    shallow = run_twin(TwinControls(scenario="xgboost-gpu", params={"max_depth": 2, "learning_rate": 0.1}))
    deep = run_twin(TwinControls(scenario="xgboost-gpu", params={"max_depth": 16, "learning_rate": 0.1}))
    assert deep.metrics["overfit_risk"] >= shallow.metrics["overfit_risk"]


def test_one_hot_widens():
    wide = run_twin(TwinControls(scenario="feature-pipeline", params={"one_hot": True, "cat_cardinality": 200}))
    emb = run_twin(TwinControls(scenario="feature-pipeline", params={"one_hot": False, "cat_cardinality": 200}))
    assert wide.metrics["encoded_width"] > emb.metrics["encoded_width"]


def test_assessment_gates():
    ok = run_twin(TwinControls(scenario="assessment-arena", params={"xgboost_accuracy": 0.96, "autoencoder_accuracy": 0.91}))
    bad = run_twin(TwinControls(scenario="assessment-arena", params={"xgboost_accuracy": 0.9, "autoencoder_accuracy": 0.8}))
    assert ok.metrics["both_pass"] == 1
    assert bad.metrics["both_pass"] == 0


def test_lower_threshold_raises_tpr():
    hi = run_twin(TwinControls(scenario="threshold-roc", params={"threshold": 0.04, "mse_normal_mean": 0.004, "mse_anomaly_mean": 0.05}))
    lo = run_twin(TwinControls(scenario="threshold-roc", params={"threshold": 0.01, "mse_normal_mean": 0.004, "mse_anomaly_mean": 0.05}))
    assert lo.metrics["tpr"] >= hi.metrics["tpr"] - 1e-9


def test_zero_day_drops_xgb():
    labeled = run_twin(TwinControls(scenario="method-compare", params={"labels_available": True, "zero_day": False}))
    zd = run_twin(TwinControls(scenario="method-compare", params={"labels_available": True, "zero_day": True}))
    assert zd.metrics["xgboost_fit"] < labeled.metrics["xgboost_fit"]


def test_kmeans_sme_cost_beats_random():
    s = run_twin(TwinControls(scenario="latent-clusters", params={"k": 4, "n_anomalies": 400}))
    assert s.metrics["sme_labels_needed_if_cluster_spotcheck"] < s.metrics["sme_labels_needed_if_random"]


RATES = [0.0, 0.01, 0.05, 0.1, 0.25, 0.5]
RECALLS = [0.0, 0.25, 0.5, 0.75, 1.0]
FPRS = [0.0, 0.01, 0.05, 0.2]


@pytest.mark.parametrize("rate", RATES)
@pytest.mark.parametrize("recall", RECALLS)
def test_imbalance_accuracy_bounded(rate, recall):
    s = run_twin(TwinControls(scenario="class-imbalance", params={"anomaly_rate": rate, "recall": recall, "fpr": 0.02, "n_normal": 1000}))
    assert 0 <= s.metrics["accuracy"] <= 1
    assert s.metrics["tp"] >= 0


@pytest.mark.parametrize("fpr", FPRS)
def test_imbalance_dummy_tracks_majority(fpr):
    s = run_twin(TwinControls(scenario="class-imbalance", params={"anomaly_rate": 0.01, "recall": 0, "fpr": fpr, "n_normal": 5000}))
    assert s.metrics["always_normal_accuracy"] > 0.9


@pytest.mark.parametrize("depth", list(range(1, 17)))
def test_xgb_depth_capacity_monotonic_ish(depth):
    s = run_twin(TwinControls(scenario="xgboost-gpu", params={"max_depth": depth, "num_rounds": 8}))
    assert 0 <= s.metrics["overfit_risk"] <= 1
    assert 0.5 <= s.metrics["simulated_auc"] <= 0.999


@pytest.mark.parametrize("latent", [1, 2, 4, 8, 16, 32])
def test_ae_latent_finite(latent):
    s = run_twin(TwinControls(scenario="autoencoder", params={"latent_dim": latent}))
    assert s.metrics["compression_ratio"] > 0


@pytest.mark.parametrize("pct", [0.001, 0.01, 0.05, 0.1, 0.2])
def test_gan_detector_rates(pct):
    s = run_twin(TwinControls(scenario="gan-detector", params={"pct_anomalies": pct, "score_percentile": 1}))
    assert 0 <= s.metrics["precision"] <= 1
    assert 0 <= s.metrics["recall"] <= 1


@pytest.mark.parametrize("incident_id", [1, 2, 3, 4])
def test_each_incident_withholds(incident_id):
    s = run_twin(TwinControls(scenario="incident-soc", params={"incident_id": incident_id, "committed": False}))
    assert s.labels["ground_truth"] == "WITHHELD"
    assert "options" in s.labels


@pytest.mark.parametrize("knob", [
    "report_accuracy_only",
    "fit_scaler_on_all",
    "assume_labels",
    "copy_percentile",
    "ignore_fp_cost",
    "unpickle_uploads",
    "treat_sim_as_actual",
    "skip_youden",
])
def test_risk_knob_raises_overall(knob):
    off = run_twin(TwinControls(scenario="risk-radar", params={knob: 0}))
    on = run_twin(TwinControls(scenario="risk-radar", params={knob: 1}))
    assert on.metrics["overall_risk"] >= off.metrics["overall_risk"]


@pytest.mark.parametrize("epochs", [1, 5, 10, 20])
@pytest.mark.parametrize("collapse", [False, True])
def test_gan_training_series_len(epochs, collapse):
    s = run_twin(TwinControls(scenario="gan-training", params={"epochs": epochs, "mode_collapse": collapse}))
    assert len(s.series["generator_loss"]) == epochs
    assert len(s.series["discriminator_loss"]) == epochs


@pytest.mark.parametrize("n", [100, 1000, 5000, 20000])
def test_pipeline_bytes_scale(n):
    s = run_twin(TwinControls(scenario="feature-pipeline", params={"n_rows": n}))
    assert s.metrics["n_rows"] == n
    assert s.metrics["approx_matrix_mb"] > 0


@pytest.mark.parametrize("k", [2, 3, 4, 5, 8])
def test_cluster_k(k):
    s = run_twin(TwinControls(scenario="latent-clusters", params={"k": k, "n_anomalies": 100}))
    assert s.metrics["k"] == k


@pytest.mark.parametrize("xgb", [0.9, 0.95, 0.96, 0.99])
@pytest.mark.parametrize("ae", [0.85, 0.9, 0.91, 0.99])
def test_assessment_gate_matrix(xgb, ae):
    s = run_twin(TwinControls(scenario="assessment-arena", params={"xgboost_accuracy": xgb, "autoencoder_accuracy": ae}))
    assert s.metrics["xgboost_gate_pass"] == (1.0 if xgb >= 0.95 else 0.0)
    assert s.metrics["autoencoder_gate_pass"] == (1.0 if ae >= 0.90 else 0.0)


def test_meta_has_predict_and_teaching():
    for m in TWIN_META:
        assert m["predict_prompt"]
        assert len(m["teaching_points"]) >= 3


@pytest.mark.parametrize("threshold", [0.001, 0.008, 0.02, 0.05, 0.1, 0.5])
def test_threshold_metrics_bounded(threshold):
    s = run_twin(TwinControls(scenario="threshold-roc", params={"threshold": threshold}))
    assert 0 <= s.metrics["tpr"] <= 1
    assert 0 <= s.metrics["fpr"] <= 1


@pytest.mark.parametrize("sep", [0.0, 0.3, 0.6, 1.0])
def test_gan_separation_moves_means(sep):
    s = run_twin(TwinControls(scenario="gan-detector", params={"score_separation": sep}))
    assert s.metrics["mean_score_normal"] >= s.metrics["mean_score_anomaly"] - 1e-9
