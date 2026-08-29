"""Educational (not production IDS) simulations.

These models exist so learners can predict, manipulate knobs, and see
directional effects that match NVIDIA course *concepts*. They do not
reproduce unpublished KDD99 leaderboard numbers.
"""

from __future__ import annotations

import math
from typing import Any

from .state import TwinControls, TwinState, clamp, safe_div


def _gauss_cdf(x: float, mu: float, sigma: float) -> float:
    sigma = max(sigma, 1e-6)
    return 0.5 * (1.0 + math.erf((x - mu) / (sigma * math.sqrt(2.0))))


def run_twin(controls: TwinControls) -> TwinState:
    fn = SCENARIOS[controls.scenario]
    state = fn(controls.params)
    state.evidence_type = state.evidence_type
    if state.evidence_type.value == "ACTUAL_RUN":
        # Simulations must never self-label as actual measurements.
        state.evidence_type = type(state.evidence_type).SIMULATED_RESULT
        state.warnings.append("Simulation outputs cannot be labeled ACTUAL_RUN.")
    return state


def feature_pipeline(params: dict[str, Any]) -> TwinState:
    n_rows = int(clamp(float(params.get("n_rows", 50_000)), 100, 5_000_000))
    cat_cardinality = int(clamp(float(params.get("cat_cardinality", 80)), 3, 500))
    one_hot = bool(params.get("one_hot", True))
    scale = bool(params.get("scale", True))
    numeric = 22  # Lab 1 slide table
    categorical = 7  # encoded categoricals in the notebooks
    encoded = cat_cardinality if one_hot else 8  # embedding-ish width
    width = numeric + encoded
    bytes_est = n_rows * width * (4 if scale else 8)
    return TwinState(
        scenario="feature-pipeline",
        notes="KDD99-style feature groups. Counts are educational, aligned to course tables.",
        metrics={
            "basic_features": 9,
            "content_features": 13,
            "traffic_features": 9,
            "numeric_features_slide": 22,
            "categorical_raw": categorical,
            "encoded_width": float(encoded),
            "model_input_dim": float(width),
            "n_rows": float(n_rows),
            "approx_matrix_mb": bytes_est / 1e6,
        },
        labels={
            "groups": ["basic", "content", "traffic"],
            "encoding": "one-hot" if one_hot else "entity-embedding",
            "scaled": scale,
            "must_fit_scaler_on_train_only": True,
        },
        warnings=[] if one_hot else [
            "Lab notebooks one-hot encode categoricals; entity embeddings appear on Lab 2 slides as an alternative."
        ],
    )


def class_imbalance(params: dict[str, Any]) -> TwinState:
    n_normal = int(clamp(float(params.get("n_normal", 10_000)), 10, 1_000_000))
    anomaly_rate = clamp(float(params.get("anomaly_rate", 0.01)), 0.0, 0.9)
    recall = clamp(float(params.get("recall", 0.9)), 0.0, 1.0)
    fpr = clamp(float(params.get("fpr", 0.02)), 0.0, 1.0)
    n_anom = int(round(n_normal * anomaly_rate / max(1e-9, 1 - anomaly_rate)))
    if anomaly_rate >= 0.999:
        n_anom = n_normal * 9
    tp = recall * n_anom
    fn = n_anom - tp
    fp = fpr * n_normal
    tn = n_normal - fp
    total = n_normal + n_anom
    acc = safe_div(tp + tn, total)
    prec = safe_div(tp, tp + fp)
    f1 = safe_div(2 * prec * recall, prec + recall)
    dummy_acc = safe_div(n_normal, total)  # always predict normal
    return TwinState(
        scenario="class-imbalance",
        notes="Accuracy can look excellent while missing attacks. Course: accuracy is often misleading under imbalance.",
        metrics={
            "n_normal": float(n_normal),
            "n_anomaly": float(n_anom),
            "anomaly_rate": safe_div(n_anom, total),
            "tp": tp,
            "fp": fp,
            "tn": tn,
            "fn": fn,
            "accuracy": acc,
            "precision": prec,
            "recall": recall,
            "f1": f1,
            "always_normal_accuracy": dummy_acc,
            "accuracy_minus_dummy": acc - dummy_acc,
        },
        labels={"decision_rule": "score >= threshold (conceptual)"},
        warnings=["Always-normal baseline accuracy is high when attacks are rare — do not celebrate accuracy alone."],
    )


def xgboost_gpu(params: dict[str, Any]) -> TwinState:
    n_rows = float(clamp(float(params.get("n_rows", 100_000)), 1000, 2e7))
    max_depth = int(clamp(float(params.get("max_depth", 8)), 1, 16))
    num_rounds = int(clamp(float(params.get("num_rounds", 10)), 1, 2000))
    learning_rate = clamp(float(params.get("learning_rate", 0.1)), 0.001, 1.0)
    tree_method = str(params.get("tree_method", "gpu_hist"))
    objective = str(params.get("objective", "binary:logistic"))
    gpu = tree_method.startswith("gpu")
    # Educational relative time model: hist+GPU much faster; depth and rounds cost.
    cpu_hist = 0.012 * n_rows * num_rounds * (max_depth / 8) / 1e3
    gpu_hist = cpu_hist * 0.08
    train_s = gpu_hist if gpu else cpu_hist * (2.2 if tree_method == "exact" else 1.0)
    overfit_risk = clamp((max_depth - 4) / 12 + (0.3 - learning_rate), 0, 1)
    capacity = clamp(max_depth / 16 * math.log1p(num_rounds) / 4, 0, 1)
    auc = clamp(0.72 + 0.22 * capacity - 0.08 * overfit_risk + (0.03 if gpu else 0), 0.5, 0.999)
    return TwinState(
        scenario="xgboost-gpu",
        notes="Relative training time is a teaching model. Real RAPIDS/XGBoost timings require an ACTUAL_RUN import.",
        metrics={
            "n_rows": n_rows,
            "max_depth": float(max_depth),
            "num_rounds": float(num_rounds),
            "learning_rate": learning_rate,
            "relative_train_seconds": train_s,
            "overfit_risk": overfit_risk,
            "simulated_auc": auc,
            "models_you_could_try_in_budget": safe_div(300.0, max(train_s, 0.05)),
        },
        labels={
            "tree_method": tree_method,
            "objective": objective,
            "gpu": gpu,
            "course_hint": "Lab 1: GPU XGBoost is typically one parameter (tree_method) plus a GPU build.",
        },
        series={
            "boosting_train_error": [max(0.02, 0.35 * math.exp(-i * learning_rate * 0.8)) for i in range(num_rounds)],
        },
        warnings=[] if gpu else ["CPU hist/exact will not demonstrate RAPIDS bandwidth; still valid conceptually."],
    )


def autoencoder(params: dict[str, Any]) -> TwinState:
    latent = int(clamp(float(params.get("latent_dim", 4)), 1, 64))
    dropout = clamp(float(params.get("dropout", 0.2)), 0.0, 0.8)
    epochs = int(clamp(float(params.get("max_epochs", 10)), 1, 200))
    pct_anom = clamp(float(params.get("pct_anomalies", 0.01)), 0.001, 0.5)
    input_dim = int(clamp(float(params.get("input_dim", 114)), 8, 512))
    # More anomalies in train → AE may learn to reconstruct attacks too (Lab 2 research question).
    mu_n, sd_n = 0.004, 0.002
    mu_a = 0.05 * clamp(1.3 - 1.1 * pct_anom, 0.25, 1.4)
    sd_a = 0.02
    bottleneck_penalty = clamp((latent - 8) / 40, -0.2, 0.5)
    mu_a = mu_a * (1.0 - 0.35 * bottleneck_penalty)
    train_loss = [max(0.001, 0.12 * math.exp(-e / max(3, epochs / 4)) + 0.01 * dropout) for e in range(epochs)]
    val_loss = [x * (0.75 - 0.15 * dropout) for x in train_loss]  # Lab 2: train loss > val because dropout off at val
    sep = safe_div(mu_a - mu_n, sd_a + sd_n)
    return TwinState(
        scenario="autoencoder",
        notes="Reconstruction distributions are educational. Lab 2 narrative cites ~0.004 vs ~0.05 as an observed example in that notebook, labeled EXPECTED_RESULT when quoting the notebook.",
        metrics={
            "latent_dim": float(latent),
            "dropout": dropout,
            "max_epochs": float(epochs),
            "pct_anomalies": pct_anom,
            "input_dim": float(input_dim),
            "mse_normal_mean": mu_n,
            "mse_anomaly_mean": mu_a,
            "separation": sep,
            "compression_ratio": safe_div(input_dim, latent),
        },
        series={"train_loss": train_loss, "val_loss": val_loss},
        labels={
            "loss": "mse",
            "optimizer": "adam",
            "uses_labels_for_training": False,
        },
        warnings=["Training loss can exceed validation loss when dropout is enabled only during training (Lab 2)."],
    )


def threshold_roc(params: dict[str, Any]) -> TwinState:
    mu_n = float(params.get("mse_normal_mean", 0.004))
    mu_a = float(params.get("mse_anomaly_mean", 0.05))
    sd_n = clamp(float(params.get("sd_normal", 0.003)), 1e-4, 1)
    sd_a = clamp(float(params.get("sd_anomaly", 0.02)), 1e-4, 1)
    threshold = float(params.get("threshold", 0.02))
    anomaly_rate = clamp(float(params.get("anomaly_rate", 0.01)), 0.0, 0.5)
    n = int(clamp(float(params.get("n", 20_000)), 100, 200_000))
    tpr = 1.0 - _gauss_cdf(threshold, mu_a, sd_a)
    fpr = 1.0 - _gauss_cdf(threshold, mu_n, sd_n)
    tpr, fpr = clamp(tpr, 0, 1), clamp(fpr, 0, 1)
    n_a = int(round(n * anomaly_rate))
    n_n = n - n_a
    tp, fn = tpr * n_a, (1 - tpr) * n_a
    fp, tn = fpr * n_n, (1 - fpr) * n_n
    acc = safe_div(tp + tn, n)
    youden = tpr - fpr
    # Sweep for recommended threshold (Lab assessment: TPR - FPR)
    grid = [mu_n + i * (mu_a - mu_n + 3 * sd_a) / 40 for i in range(41)]
    best_t, best_y = threshold, -1.0
    fprs, tprs = [], []
    for t in grid:
        tt = clamp(1.0 - _gauss_cdf(t, mu_a, sd_a), 0, 1)
        ff = clamp(1.0 - _gauss_cdf(t, mu_n, sd_n), 0, 1)
        fprs.append(ff)
        tprs.append(tt)
        y = tt - ff
        if y > best_y:
            best_y, best_t = y, t
    auc = 0.0
    for i in range(1, len(fprs)):
        auc += abs(fprs[i] - fprs[i - 1]) * (tprs[i] + tprs[i - 1]) / 2
    auc = clamp(auc, 0.5, 1.0) if fprs[0] >= fprs[-1] else clamp(1 - auc, 0.5, 1.0)
    # Trapezoid on FPR increasing
    pairs = sorted(zip(fprs, tprs))
    auc2 = 0.0
    for i in range(1, len(pairs)):
        auc2 += (pairs[i][0] - pairs[i - 1][0]) * (pairs[i][1] + pairs[i - 1][1]) / 2
    auc2 = clamp(auc2, 0.0, 1.0)
    return TwinState(
        scenario="threshold-roc",
        notes="Threshold is a business choice. Lab 2/assessment discuss maximizing TPR while minimizing FPR (Youden-style).",
        metrics={
            "threshold": threshold,
            "tpr": tpr,
            "fpr": fpr,
            "accuracy": acc,
            "precision": safe_div(tp, tp + fp),
            "youden_j": youden,
            "suggested_threshold_youden": best_t,
            "suggested_youden": best_y,
            "auc": auc2,
            "tp": tp,
            "fp": fp,
            "tn": tn,
            "fn": fn,
        },
        series={"fpr": [p[0] for p in pairs], "tpr": [p[1] for p in pairs]},
        labels={"positive_class": "anomaly", "score": "reconstruction_or_attack_probability"},
        warnings=["0.5 is the Lab 1 binary-logistic default, not an autoencoder reconstruction threshold."],
    )


def gan_training(params: dict[str, Any]) -> TwinState:
    epochs = int(clamp(float(params.get("epochs", 10)), 1, 200))
    lr = clamp(float(params.get("learning_rate", 1e-5)), 1e-7, 1e-2)
    d_strength = clamp(float(params.get("discriminator_capacity", 1.0)), 0.1, 3.0)
    mode_collapse = bool(params.get("mode_collapse", False))
    vanishing = bool(params.get("vanishing_gradients", False))
    g_loss, d_loss = [], []
    g, d = 1.2, 0.9
    for e in range(epochs):
        d += (0.15 * d_strength - 0.08 * g) * (0.3 + 10 * lr)
        g += (0.12 - 0.1 * d) * (0.3 + 10 * lr)
        if vanishing:
            g *= 0.97
            d = min(d, 0.05 + 0.02 * e)
        if mode_collapse:
            g = 0.4 + 0.02 * math.sin(e)
        g = clamp(g, 0.02, 3)
        d = clamp(d, 0.02, 3)
        g_loss.append(g)
        d_loss.append(d)
    converged = abs(g_loss[-1] - d_loss[-1]) < 0.35 and not mode_collapse and not vanishing
    return TwinState(
        scenario="gan-training",
        notes="Loss curves are schematic. Lab 3 treats late-stage convergence as a sign of optimality; assessment slides list failure modes.",
        metrics={
            "epochs": float(epochs),
            "learning_rate": lr,
            "final_g_loss": g_loss[-1],
            "final_d_loss": d_loss[-1],
            "loss_gap": abs(g_loss[-1] - d_loss[-1]),
            "converged_schematic": 1.0 if converged else 0.0,
        },
        series={"generator_loss": g_loss, "discriminator_loss": d_loss},
        labels={
            "train_on": "normal packets only",
            "g_activation": "tanh",
            "d_output": "sigmoid probability",
            "mode_collapse": mode_collapse,
            "vanishing_gradients": vanishing,
        },
        warnings=["GANs can fail to reach Nash equilibrium; SGD was not designed for that game (assessment slides)."],
    )


def gan_detector(params: dict[str, Any]) -> TwinState:
    pct = clamp(float(params.get("pct_anomalies", 0.01)), 0.001, 0.3)
    percentile = clamp(float(params.get("score_percentile", 1.0)), 0.1, 20.0)
    sep = clamp(float(params.get("score_separation", 0.6)), 0.0, 1.0)
    n = int(clamp(float(params.get("n_test", 10_000)), 100, 200_000))
    # D-score high ≈ normal (Lab 3 hope: ~1 normal, ~0 anomaly)
    n_a = int(round(n * pct))
    n_n = n - n_a
    # Lowest percentile% predicted as anomaly
    pred_a = int(round(n * percentile / 100.0))
    # With separation, most true anomalies fall in the low tail
    tp = min(n_a, int(round(pred_a * (0.2 + 0.8 * sep))))
    fp = max(0, pred_a - tp)
    fn = n_a - tp
    tn = n_n - fp
    return TwinState(
        scenario="gan-detector",
        notes="Lab 3 heuristic: if ~1% of test is anomalous, take the lowest 1% of D-scores. Mismatching percentile vs true rate hurts precision/recall.",
        metrics={
            "true_anomaly_rate": pct,
            "score_percentile_cutoff": percentile,
            "tp": float(tp),
            "fp": float(fp),
            "tn": float(tn),
            "fn": float(fn),
            "precision": safe_div(tp, tp + fp),
            "recall": safe_div(tp, tp + fn),
            "accuracy": safe_div(tp + tn, n),
            "mean_score_normal": 0.5 + 0.45 * sep,
            "mean_score_anomaly": 0.5 - 0.45 * sep,
        },
        warnings=["Percentile cutoffs silently assume you know the contamination rate."],
    )


def method_compare(params: dict[str, Any]) -> TwinState:
    labels_available = bool(params.get("labels_available", True))
    rarity = clamp(float(params.get("anomaly_rate", 0.01)), 0.001, 0.5)
    non_gaussian = bool(params.get("non_gaussian", False))
    zero_day = bool(params.get("zero_day", False))
    xgb = 0.92 if labels_available and not zero_day else 0.15
    ae = 0.55 + 0.25 * (1 if rarity <= 0.05 else 0.4) + (0.0 if labels_available else 0.1)
    ae -= 0.18 if non_gaussian else 0
    gan = 0.50 + (0.15 if zero_day or not labels_available else 0.05) + (0.12 if non_gaussian else 0)
    if rarity > 0.2:
        ae *= 0.75  # Lab 2: rarity matters for AE
    return TwinState(
        scenario="method-compare",
        notes="Scores are preference weights for teaching trade-offs, not benchmark results. There is no universally best detector.",
        metrics={
            "xgboost_fit": clamp(xgb, 0, 1),
            "autoencoder_fit": clamp(ae, 0, 1),
            "gan_fit": clamp(gan, 0, 1),
            "anomaly_rate": rarity,
        },
        labels={
            "labels_available": labels_available,
            "zero_day": zero_day,
            "non_gaussian": non_gaussian,
            "recommendation": max(
                [
                    ("xgboost", xgb),
                    ("autoencoder", ae),
                    ("gan", gan),
                ],
                key=lambda t: t[1],
            )[0],
        },
        warnings=["Do not treat these bars as KDD99 accuracy. Import an ACTUAL_RUN to compare real experiments."],
    )


def latent_clusters(params: dict[str, Any]) -> TwinState:
    k = int(clamp(float(params.get("k", 4)), 2, 12))
    purity = clamp(float(params.get("cluster_purity", 0.7)), 0.1, 1.0)
    n_anom = int(clamp(float(params.get("n_anomalies", 400)), 20, 20_000))
    families = ["DoS", "Probe", "R2L", "U2R"]
    sizes = []
    remaining = n_anom
    for i in range(k):
        share = n_anom // k + (1 if i < n_anom % k else 0)
        sizes.append(share)
        remaining -= share
    return TwinState(
        scenario="latent-clusters",
        notes="Lab 2: k-means on latent codes of *predicted* anomalies can propose labels for SMEs. Majority-label per cluster is a heuristic.",
        metrics={
            "k": float(k),
            "n_anomalies_clustered": float(n_anom),
            "mean_majority_purity": purity,
            "sme_labels_needed_if_random": float(n_anom),
            "sme_labels_needed_if_cluster_spotcheck": float(k * 15),
        },
        labels={"families_in_kdd99": families, "cluster_sizes": sizes},
        warnings=["Cluster majority ≠ ground truth. This is a labeling accelerator, not multi-class proof."],
    )


def assessment_arena(params: dict[str, Any]) -> TwinState:
    xgb_acc = clamp(float(params.get("xgboost_accuracy", 0.96)), 0, 1)
    ae_acc = clamp(float(params.get("autoencoder_accuracy", 0.91)), 0, 1)
    test_size = clamp(float(params.get("test_size", 0.25)), 0.05, 0.5)
    num_class = int(clamp(float(params.get("num_class", 5)), 2, 40))
    lr = float(params.get("ae_learning_rate", 1e-4))
    xgb_pass = xgb_acc >= 0.95
    ae_pass = ae_acc >= 0.90
    lr_ok = 5e-5 <= lr <= 5e-3
    return TwinState(
        scenario="assessment-arena",
        notes="Assessment notebook gates: XGBoost accuracy > 95% (later text says greater than 95%) and autoencoder accuracy > 90%. NSL-KDD is a distinct dataset.",
        metrics={
            "xgboost_accuracy": xgb_acc,
            "autoencoder_accuracy": ae_acc,
            "test_size": test_size,
            "num_class": float(num_class),
            "ae_learning_rate": lr,
            "xgboost_gate_pass": 1.0 if xgb_pass else 0.0,
            "autoencoder_gate_pass": 1.0 if ae_pass else 0.0,
            "both_pass": 1.0 if (xgb_pass and ae_pass) else 0.0,
        },
        labels={
            "dataset": "NSL-KDD",
            "xgb_objective_expected": "multi:softmax",
            "tree_method_expected": "gpu_hist",
            "ae_lr_hint": "order of 1e-4",
            "learning_rate_plausible": lr_ok,
        },
        warnings=[]
        if lr_ok
        else ["Assessment hint: think in the order of 10e-4 for AE learning rate."],
    )


def incident_soc(params: dict[str, Any]) -> TwinState:
    from .catalog import INCIDENT_TRUTH

    incident_id = int(clamp(float(params.get("incident_id", 1)), 1, 4))
    committed = bool(params.get("committed", False))
    diagnosis = str(params.get("diagnosis", "")).strip()
    pack = INCIDENT_TRUTH[incident_id]
    truth = pack["id"]
    match = 1.0 if committed and diagnosis == truth else 0.0
    labels: dict[str, Any] = {
        "incident_id": incident_id,
        "title": pack["title"],
        "symptoms": pack["symptoms"],
        "committed": committed,
        "options": [INCIDENT_TRUTH[i]["id"] for i in sorted(INCIDENT_TRUTH)],
        "diagnosis": diagnosis if committed else "",
    }
    if committed:
        labels["ground_truth"] = truth
        labels["correct"] = bool(match)
    else:
        labels["ground_truth"] = "WITHHELD"
        labels["hint"] = "Commit a diagnosis before the twin reveals ground truth."
    return TwinState(
        scenario="incident-soc",
        notes="Educational SOC desk. Ground truth is withheld until commit_diagnosis/committed is true.",
        metrics={
            "incident_id": float(incident_id),
            "committed": 1.0 if committed else 0.0,
            "diagnosis_match": match,
            "options_count": float(len(INCIDENT_TRUTH)),
        },
        labels=labels,
        warnings=["This is a teaching incident, not a live packet capture."],
    )


def risk_radar(params: dict[str, Any]) -> TwinState:
    knobs = {
        "report_accuracy_only": clamp(float(params.get("report_accuracy_only", 0)), 0, 1),
        "fit_scaler_on_all": clamp(float(params.get("fit_scaler_on_all", 0)), 0, 1),
        "assume_labels": clamp(float(params.get("assume_labels", 0)), 0, 1),
        "copy_percentile": clamp(float(params.get("copy_percentile", 0)), 0, 1),
        "ignore_fp_cost": clamp(float(params.get("ignore_fp_cost", 0)), 0, 1),
        "unpickle_uploads": clamp(float(params.get("unpickle_uploads", 0)), 0, 1),
        "treat_sim_as_actual": clamp(float(params.get("treat_sim_as_actual", 0)), 0, 1),
        "skip_youden": clamp(float(params.get("skip_youden", 0)), 0, 1),
    }
    risks = {
        "accuracy_trap": knobs["report_accuracy_only"] * 0.7 + knobs["ignore_fp_cost"] * 0.3,
        "scaler_leak": knobs["fit_scaler_on_all"],
        "zero_day_blind": knobs["assume_labels"],
        "percentile_mismatch": knobs["copy_percentile"],
        "soc_fatigue": knobs["ignore_fp_cost"] * 0.6 + knobs["skip_youden"] * 0.4,
        "pickle_exec": knobs["unpickle_uploads"],
        "sim_cited_as_fact": knobs["treat_sim_as_actual"],
        "bad_operating_point": knobs["skip_youden"] * 0.7 + knobs["copy_percentile"] * 0.3,
    }
    overall = sum(risks.values()) / len(risks)
    drills = {
        "accuracy_trap": "class-imbalance",
        "scaler_leak": "feature-pipeline",
        "zero_day_blind": "method-compare",
        "percentile_mismatch": "gan-detector",
        "soc_fatigue": "threshold-roc",
        "pickle_exec": "risk-radar",
        "sim_cited_as_fact": "method-compare",
        "bad_operating_point": "threshold-roc",
    }
    lit = [k for k, v in risks.items() if v >= 0.5]
    return TwinState(
        scenario="risk-radar",
        notes="Operational risk scores are teaching weights, not an actuarial model.",
        metrics={
            **{f"risk_{k}": v for k, v in risks.items()},
            "overall_risk": overall,
            "lit_count": float(len(lit)),
            **knobs,
        },
        labels={"lit_risks": lit, "drills": {k: drills[k] for k in lit}, "knobs": knobs},
        warnings=["Turn a knob, predict which risk lights, then run. Scores stay SIMULATED_RESULT."],
    )


SCENARIOS = {
    "feature-pipeline": feature_pipeline,
    "class-imbalance": class_imbalance,
    "xgboost-gpu": xgboost_gpu,
    "autoencoder": autoencoder,
    "threshold-roc": threshold_roc,
    "gan-training": gan_training,
    "gan-detector": gan_detector,
    "method-compare": method_compare,
    "latent-clusters": latent_clusters,
    "assessment-arena": assessment_arena,
    "incident-soc": incident_soc,
    "risk-radar": risk_radar,
}


PRESETS = {
    "feature-pipeline": {"n_rows": 50000, "one_hot": True, "scale": True, "cat_cardinality": 80},
    "class-imbalance": {"n_normal": 10000, "anomaly_rate": 0.01, "recall": 0.9, "fpr": 0.02},
    "xgboost-gpu": {
        "n_rows": 100000,
        "max_depth": 8,
        "num_rounds": 10,
        "learning_rate": 0.1,
        "tree_method": "gpu_hist",
        "objective": "binary:logistic",
    },
    "autoencoder": {"latent_dim": 4, "dropout": 0.2, "max_epochs": 10, "pct_anomalies": 0.01, "input_dim": 114},
    "threshold-roc": {
        "mse_normal_mean": 0.004,
        "mse_anomaly_mean": 0.05,
        "threshold": 0.02,
        "anomaly_rate": 0.01,
        "n": 20000,
    },
    "gan-training": {"epochs": 10, "learning_rate": 1e-5, "mode_collapse": False, "vanishing_gradients": False},
    "gan-detector": {"pct_anomalies": 0.01, "score_percentile": 1.0, "score_separation": 0.7, "n_test": 10000},
    "method-compare": {"labels_available": False, "anomaly_rate": 0.01, "zero_day": True, "non_gaussian": True},
    "latent-clusters": {"k": 4, "cluster_purity": 0.72, "n_anomalies": 400},
    "assessment-arena": {
        "xgboost_accuracy": 0.96,
        "autoencoder_accuracy": 0.91,
        "test_size": 0.25,
        "num_class": 5,
        "ae_learning_rate": 1e-4,
    },
    "incident-soc": {"incident_id": 1, "committed": False, "diagnosis": ""},
    "risk-radar": {
        "report_accuracy_only": 0,
        "fit_scaler_on_all": 0,
        "assume_labels": 0,
        "copy_percentile": 0,
        "ignore_fp_cost": 0,
        "unpickle_uploads": 0,
        "treat_sim_as_actual": 0,
        "skip_youden": 0,
    },
}
