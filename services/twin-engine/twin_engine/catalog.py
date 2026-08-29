"""Twin metadata, predict prompts, teaching points, and curated suggestions.

Suggestions are validated by tests: every params dict must run and stay SIMULATED_RESULT.
"""

from __future__ import annotations

from typing import Any

TWIN_META: list[dict[str, Any]] = [
    {
        "id": "feature-pipeline",
        "title": "KDD99 feature pipeline",
        "level": "fundamentals",
        "predict_prompt": "If you one-hot a high-cardinality service column, what happens to model input width?",
        "teaching_points": [
            "KDD rows group into basic, content, and traffic features.",
            "Seven categoricals become numeric via one-hot in the labs.",
            "Scalers must be fit on train only (assessment warning).",
        ],
    },
    {
        "id": "class-imbalance",
        "title": "Class imbalance vs accuracy",
        "level": "metrics",
        "predict_prompt": "If attacks are 1% and a model always says normal, what accuracy do you expect?",
        "teaching_points": [
            "Always-normal accuracy tracks the majority class.",
            "Recall can be zero while accuracy looks excellent.",
            "pct_anomalies changes the story the metric tells.",
        ],
    },
    {
        "id": "xgboost-gpu",
        "title": "GPU XGBoost boosting",
        "level": "lab1",
        "predict_prompt": "Same depth and rounds, only tree_method=gpu_hist: what should move most?",
        "teaching_points": [
            "Boosting adds trees that fix leftovers.",
            "gpu_hist is a speed knob, not an automatic AUC gift.",
            "Deeper trees raise capacity and overfit risk.",
        ],
    },
    {
        "id": "autoencoder",
        "title": "Deep autoencoder reconstruction",
        "level": "lab2",
        "predict_prompt": "If you raise pct_anomalies in the training mix, do normal vs attack reconstruction means separate more or less?",
        "teaching_points": [
            "The AE photocopies x_train, not y.",
            "Attacks are rows the photocopy cannot cheaply reconstruct.",
            "Dropout can make train loss look worse than validation.",
        ],
    },
    {
        "id": "threshold-roc",
        "title": "Threshold / ROC flight sim",
        "level": "metrics",
        "predict_prompt": "If you lower the reconstruction fence, what happens to TPR directionally?",
        "teaching_points": [
            "0.5 is a logistic default, not an MSE threshold.",
            "Youden-style TPR−FPR is the assessment recipe.",
            "False alarms have a business cost.",
        ],
    },
    {
        "id": "gan-training",
        "title": "GAN training loop",
        "level": "lab3",
        "predict_prompt": "When updating G, should D stay trainable in the Lab 3 recipe?",
        "teaching_points": [
            "G forges, D detectives; labels are fake vs real.",
            "Lab 3 freezes D while targeting label 1 through the stack.",
            "Mode collapse and vanishing gradients are named failure modes.",
        ],
    },
    {
        "id": "gan-detector",
        "title": "Discriminator as detector",
        "level": "lab3",
        "predict_prompt": "True anomalies are 5% but you still cut the lowest 1% of D-scores. What fails first?",
        "teaching_points": [
            "Low D-score is the anomaly signal in Lab 3.",
            "The 1% cut copies the test mix they built.",
            "Mismatching percentile vs contamination hurts recall.",
        ],
    },
    {
        "id": "method-compare",
        "title": "XGB vs AE vs GAN",
        "level": "synthesis",
        "predict_prompt": "No labels and a possible zero-day: which lab family is still eligible?",
        "teaching_points": [
            "Supervised XGB needs a named taxonomy.",
            "AE likes rarity and reconstructable normals.",
            "GAN is posed when Gaussian/correlated assumptions fail.",
        ],
    },
    {
        "id": "latent-clusters",
        "title": "Latent k-means labeling",
        "level": "lab2",
        "predict_prompt": "If you cluster predicted-anomaly latents into k=4, how does SME labeling cost change vs labeling every row?",
        "teaching_points": [
            "Cluster majority is a heuristic, not ground truth.",
            "The point is fewer SME spot-checks.",
            "DoS/Probe/R2L/U2R are the families the course names.",
        ],
    },
    {
        "id": "assessment-arena",
        "title": "NSL-KDD assessment arena",
        "level": "assessment",
        "predict_prompt": "Does removing KDD duplicates make unsupervised classification easier or slightly harder per the assessment text?",
        "teaching_points": [
            "NSL-KDD is not the Lab 1 pickle.",
            "Gates: XGB accuracy >95%, AE accuracy >90%.",
            "Passing a gate is not the same as catching U2R.",
        ],
    },
    {
        "id": "incident-soc",
        "title": "SOC incident desk (diagnosis withheld)",
        "level": "incident",
        "predict_prompt": "Read the symptoms. Commit one root-cause id before the twin reveals ground truth.",
        "teaching_points": [
            "Ground truth stays hidden until you commit.",
            "Symptoms are educational, not a live packet capture.",
            "Each incident maps to a modeled course risk.",
        ],
    },
    {
        "id": "risk-radar",
        "title": "Operational risk radar",
        "level": "ops",
        "predict_prompt": "If the team reports only accuracy and fits the scaler on all rows, which two risks light up first?",
        "teaching_points": [
            "Practices map to technical, security, and business risk.",
            "Radar scores are SIMULATED_RESULT teaching weights.",
            "Each lit risk deep-links to a drill twin.",
        ],
    },
]

# 3–4 curated suggested scenarios per twin.
SUGGESTIONS: dict[str, list[dict[str, Any]]] = {
    "feature-pipeline": [
        {"id": "lab-onehot", "title": "Lab-style one-hot", "params": {"n_rows": 50000, "one_hot": True, "scale": True, "cat_cardinality": 80}},
        {"id": "wide-service", "title": "High-cardinality service", "params": {"n_rows": 50000, "one_hot": True, "scale": True, "cat_cardinality": 400}},
        {"id": "embedding-alt", "title": "Entity-embedding alternative", "params": {"n_rows": 50000, "one_hot": False, "scale": True, "cat_cardinality": 80}},
        {"id": "tiny-sample", "title": "Tiny matrix", "params": {"n_rows": 500, "one_hot": True, "scale": False, "cat_cardinality": 10}},
    ],
    "class-imbalance": [
        {"id": "one-percent", "title": "1% attacks, decent recall", "params": {"n_normal": 10000, "anomaly_rate": 0.01, "recall": 0.9, "fpr": 0.02}},
        {"id": "always-normal", "title": "Lazy always-normal", "params": {"n_normal": 10000, "anomaly_rate": 0.01, "recall": 0.0, "fpr": 0.0}},
        {"id": "flood", "title": "20% attacks", "params": {"n_normal": 8000, "anomaly_rate": 0.2, "recall": 0.85, "fpr": 0.05}},
        {"id": "zero-fpr-miss", "title": "No false alarms, many misses", "params": {"n_normal": 10000, "anomaly_rate": 0.05, "recall": 0.2, "fpr": 0.0}},
    ],
    "xgboost-gpu": [
        {"id": "lab-gpu", "title": "Lab 1 gpu_hist default-ish", "params": {"n_rows": 100000, "max_depth": 8, "num_rounds": 10, "learning_rate": 0.1, "tree_method": "gpu_hist", "objective": "binary:logistic"}},
        {"id": "cpu-hist", "title": "CPU hist, same trees", "params": {"n_rows": 100000, "max_depth": 8, "num_rounds": 10, "learning_rate": 0.1, "tree_method": "hist", "objective": "binary:logistic"}},
        {"id": "deep-overfit", "title": "Deep trees, little shrinkage", "params": {"n_rows": 20000, "max_depth": 16, "num_rounds": 40, "learning_rate": 0.3, "tree_method": "gpu_hist", "objective": "binary:logistic"}},
        {"id": "shallow-multi", "title": "Shallow multi:softmax", "params": {"n_rows": 80000, "max_depth": 3, "num_rounds": 20, "learning_rate": 0.05, "tree_method": "gpu_hist", "objective": "multi:softmax"}},
    ],
    "autoencoder": [
        {"id": "lab-rare", "title": "Lab 2 ~1% mix", "params": {"latent_dim": 4, "dropout": 0.2, "max_epochs": 10, "pct_anomalies": 0.01, "input_dim": 114}},
        {"id": "contaminated", "title": "5% attacks in train", "params": {"latent_dim": 4, "dropout": 0.2, "max_epochs": 10, "pct_anomalies": 0.05, "input_dim": 114}},
        {"id": "wide-latent", "title": "Wide bottleneck", "params": {"latent_dim": 32, "dropout": 0.1, "max_epochs": 12, "pct_anomalies": 0.01, "input_dim": 114}},
        {"id": "heavy-dropout", "title": "Heavy dropout", "params": {"latent_dim": 4, "dropout": 0.5, "max_epochs": 15, "pct_anomalies": 0.01, "input_dim": 114}},
    ],
    "threshold-roc": [
        {"id": "youden-ish", "title": "Fence near Lab 2 example means", "params": {"mse_normal_mean": 0.004, "mse_anomaly_mean": 0.05, "threshold": 0.02, "anomaly_rate": 0.01, "n": 20000}},
        {"id": "copy-half", "title": "Copied 0.5 onto MSE", "params": {"mse_normal_mean": 0.004, "mse_anomaly_mean": 0.05, "threshold": 0.5, "anomaly_rate": 0.01, "n": 20000}},
        {"id": "too-tight", "title": "Very tight fence", "params": {"mse_normal_mean": 0.004, "mse_anomaly_mean": 0.05, "threshold": 0.006, "anomaly_rate": 0.01, "n": 20000}},
        {"id": "common-attacks", "title": "10% attacks, same fence", "params": {"mse_normal_mean": 0.004, "mse_anomaly_mean": 0.05, "threshold": 0.02, "anomaly_rate": 0.1, "n": 20000}},
    ],
    "gan-training": [
        {"id": "lab-loop", "title": "Calm Lab 3-ish loop", "params": {"epochs": 10, "learning_rate": 1e-5, "mode_collapse": False, "vanishing_gradients": False, "discriminator_capacity": 1.0}},
        {"id": "collapse", "title": "Mode collapse", "params": {"epochs": 20, "learning_rate": 1e-5, "mode_collapse": True, "vanishing_gradients": False, "discriminator_capacity": 1.0}},
        {"id": "vanish", "title": "Vanishing G", "params": {"epochs": 20, "learning_rate": 1e-5, "mode_collapse": False, "vanishing_gradients": True, "discriminator_capacity": 2.0}},
        {"id": "strong-d", "title": "Over-strong D", "params": {"epochs": 15, "learning_rate": 5e-5, "mode_collapse": False, "vanishing_gradients": False, "discriminator_capacity": 2.5}},
    ],
    "gan-detector": [
        {"id": "matched-1pct", "title": "1% mix, 1% cut", "params": {"pct_anomalies": 0.01, "score_percentile": 1.0, "score_separation": 0.8, "n_test": 10000}},
        {"id": "mismatch", "title": "5% mix, 1% cut", "params": {"pct_anomalies": 0.05, "score_percentile": 1.0, "score_separation": 0.8, "n_test": 10000}},
        {"id": "weak-sep", "title": "Weak D-score gap", "params": {"pct_anomalies": 0.01, "score_percentile": 1.0, "score_separation": 0.15, "n_test": 10000}},
        {"id": "wide-cut", "title": "10% cut on 1% mix", "params": {"pct_anomalies": 0.01, "score_percentile": 10.0, "score_separation": 0.8, "n_test": 10000}},
    ],
    "method-compare": [
        {"id": "labeled-known", "title": "Labels, known attacks", "params": {"labels_available": True, "anomaly_rate": 0.01, "zero_day": False, "non_gaussian": False}},
        {"id": "zero-day", "title": "Zero-day, no labels", "params": {"labels_available": False, "anomaly_rate": 0.01, "zero_day": True, "non_gaussian": False}},
        {"id": "weird-table", "title": "Non-Gaussian table", "params": {"labels_available": False, "anomaly_rate": 0.01, "zero_day": True, "non_gaussian": True}},
        {"id": "common-labeled", "title": "Common attacks, labels", "params": {"labels_available": True, "anomaly_rate": 0.25, "zero_day": False, "non_gaussian": False}},
    ],
    "latent-clusters": [
        {"id": "four-families", "title": "k=4 family sketch", "params": {"k": 4, "cluster_purity": 0.72, "n_anomalies": 400}},
        {"id": "two-blobs", "title": "k=2 coarse", "params": {"k": 2, "cluster_purity": 0.55, "n_anomalies": 400}},
        {"id": "pure-small", "title": "Tight small clusters", "params": {"k": 6, "cluster_purity": 0.9, "n_anomalies": 180}},
        {"id": "messy-large", "title": "Messy large set", "params": {"k": 3, "cluster_purity": 0.4, "n_anomalies": 2000}},
    ],
    "assessment-arena": [
        {"id": "both-pass", "title": "Both gates green", "params": {"xgboost_accuracy": 0.96, "autoencoder_accuracy": 0.91, "test_size": 0.25, "num_class": 5, "ae_learning_rate": 1e-4}},
        {"id": "xgb-fail", "title": "XGB under 95%", "params": {"xgboost_accuracy": 0.93, "autoencoder_accuracy": 0.92, "test_size": 0.25, "num_class": 5, "ae_learning_rate": 1e-4}},
        {"id": "ae-fail", "title": "AE under 90%", "params": {"xgboost_accuracy": 0.97, "autoencoder_accuracy": 0.84, "test_size": 0.25, "num_class": 5, "ae_learning_rate": 1e-4}},
        {"id": "wild-lr", "title": "Wild AE learning rate", "params": {"xgboost_accuracy": 0.96, "autoencoder_accuracy": 0.91, "test_size": 0.25, "num_class": 23, "ae_learning_rate": 0.2}},
    ],
    "incident-soc": [
        {"id": "acc-looks-fine", "title": "Accuracy looks fine", "params": {"incident_id": 1, "committed": False, "diagnosis": ""}},
        {"id": "ae-too-good", "title": "AE jumped after a refactor", "params": {"incident_id": 2, "committed": False, "diagnosis": ""}},
        {"id": "gan-misses", "title": "GAN recall collapsed after a dump change", "params": {"incident_id": 3, "committed": False, "diagnosis": ""}},
        {"id": "half-copied", "title": "Almost nothing flags", "params": {"incident_id": 4, "committed": False, "diagnosis": ""}},
    ],
    "risk-radar": [
        {"id": "careful-soc", "title": "Careful SOC habits", "params": {"report_accuracy_only": 0, "fit_scaler_on_all": 0, "assume_labels": 0, "copy_percentile": 0, "ignore_fp_cost": 0, "unpickle_uploads": 0, "treat_sim_as_actual": 0, "skip_youden": 0}},
        {"id": "metric-theater", "title": "Accuracy theater", "params": {"report_accuracy_only": 1, "fit_scaler_on_all": 0, "assume_labels": 0, "copy_percentile": 0, "ignore_fp_cost": 1, "unpickle_uploads": 0, "treat_sim_as_actual": 0, "skip_youden": 0}},
        {"id": "leaky-lab", "title": "Leaky scaler + copied fence", "params": {"report_accuracy_only": 0, "fit_scaler_on_all": 1, "assume_labels": 0, "copy_percentile": 1, "ignore_fp_cost": 0, "unpickle_uploads": 0, "treat_sim_as_actual": 0, "skip_youden": 1}},
        {"id": "unsafe-ops", "title": "Unsafe ops (sim-as-fact + pickle)", "params": {"report_accuracy_only": 1, "fit_scaler_on_all": 1, "assume_labels": 1, "copy_percentile": 1, "ignore_fp_cost": 1, "unpickle_uploads": 1, "treat_sim_as_actual": 1, "skip_youden": 1}},
    ],
}

INCIDENT_TRUTH: dict[int, dict[str, str]] = {
    1: {
        "id": "accuracy-trap",
        "title": "Accuracy looks fine while attacks slip through",
        "symptoms": "Night shift celebrates 99.1% accuracy. Always-normal dummy is 99.0%. Nobody opened the confusion matrix.",
    },
    2: {
        "id": "scaler-leak",
        "title": "MinMax fit on train+test",
        "symptoms": "After a 'harmless' scaling helper, test AE AUC jumps. The helper called fit_transform on the concatenated frame.",
    },
    3: {
        "id": "gan-percentile-leak",
        "title": "Lowest 1% cutoff assumes 1% contamination",
        "symptoms": "New dump is ~8% attacks. Detector still uses percentile(results, 1). Recall falls off a cliff.",
    },
    4: {
        "id": "threshold-05",
        "title": "Copying 0.5 onto reconstruction scores",
        "symptoms": "AE reconstruction means sit near 0.004 vs 0.05. Someone set threshold=0.5 'because Lab 1'. Almost nothing flags.",
    },
}


def meta_for(tid: str) -> dict[str, Any]:
    return next((m for m in TWIN_META if m["id"] == tid), {"id": tid, "title": tid, "level": "other", "predict_prompt": "", "teaching_points": []})
