"""Import real experiment artifacts as ACTUAL_RUN without overwriting raw bytes."""

from __future__ import annotations

import csv
import io
import json
from typing import Any


def parse_import(filename: str, raw: bytes, text: str | None = None) -> dict[str, Any]:
    name = filename.lower()
    payload: Any
    kind = "json"
    if name.endswith(".json"):
        payload = json.loads(raw.decode("utf-8"))
        kind = "json"
        if isinstance(payload, dict) and ("aiperf" in name or "benchmark" in str(payload).lower()):
            kind = "aiperf"
    elif name.endswith(".csv"):
        kind = "csv"
        buf = io.StringIO(raw.decode("utf-8", errors="replace"))
        reader = csv.DictReader(buf)
        payload = list(reader)[:5000]
    elif name.endswith(".prom") or "prometheus" in name:
        kind = "prometheus"
        payload = {"text": raw.decode("utf-8", errors="replace")[:200000]}
    else:
        kind = "text"
        payload = {"text": raw.decode("utf-8", errors="replace")[:200000]}
    metrics = extract_metrics(payload, kind)
    return {"kind": kind, "raw": payload, "metrics": metrics, "filename": filename}


def extract_metrics(payload: Any, kind: str) -> dict[str, Any]:
    metrics: dict[str, Any] = {}
    if isinstance(payload, dict):
        for key in (
            "accuracy",
            "auc",
            "precision",
            "recall",
            "f1",
            "tpr",
            "fpr",
            "latency_ms",
            "throughput",
            "gpu_util",
            "reconstruction_mse",
            "ttft",
            "tpot",
        ):
            if key in payload and _is_num(payload[key]):
                metrics[key] = float(payload[key])
        if "metrics" in payload and isinstance(payload["metrics"], dict):
            for k, v in payload["metrics"].items():
                if _is_num(v):
                    metrics[str(k)] = float(v)
    if kind == "csv" and isinstance(payload, list) and payload:
        row = payload[0]
        for k, v in row.items():
            if _is_num(v):
                metrics[str(k)] = float(v)
    if kind == "prometheus" and isinstance(payload, dict):
        for line in str(payload.get("text", "")).splitlines():
            if line.startswith("#") or not line.strip():
                continue
            parts = line.replace("{", " {").split()
            if len(parts) >= 2 and _is_num(parts[-1]):
                metrics[parts[0][:80]] = float(parts[-1])
                if len(metrics) > 40:
                    break
    return metrics


def _is_num(v: Any) -> bool:
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def confounders(a: dict, b: dict) -> list[str]:
    warns = []
    keys = ("gpu_type", "gpu_count", "model", "isl", "osl", "concurrency", "dataset", "pct_anomalies", "tree_method", "seed")
    ma, mb = a.get("metadata") or a, b.get("metadata") or b
    for k in keys:
        if k in ma and k in mb and ma[k] != mb[k]:
            warns.append(f"{k} differs ({ma[k]!r} vs {mb[k]!r}).")
    if a.get("metrics", {}).get("cold_start") != b.get("metrics", {}).get("cold_start") and (
        "cold" in str(a).lower() or "cold" in str(b).lower()
    ):
        warns.append("One experiment looks cold-start and the other warm.")
    return warns


def explain_experiment(exp: dict) -> dict[str, Any]:
    metrics = exp.get("metrics") or {}
    facts = [f"{k}={v}" for k, v in list(metrics.items())[:12]]
    return {
        "what_happened": facts or ["No numeric metrics parsed; raw payload preserved."],
        "important_changes": "Compare with another ACTUAL_RUN in the workbench — do not infer causality from one file.",
        "likely_explanations": [
            "Threshold or class mix may dominate accuracy.",
            "GPU vs CPU tree_method changes time more than AUC.",
        ],
        "alternative_explanations": [
            "Different random_state or pct_anomalies.",
            "Train/test leakage via scaler.",
            "Label mapping (normal idx) mismatch.",
        ],
        "what_to_check_next": [
            "Confusion matrix, not accuracy alone.",
            "Whether labels were used at train time (XGB vs AE).",
        ],
        "course_connection": "Labs 1–3 + assessment metric and method sections.",
        "evidence_type": "TUTOR_INTERPRETATION",
        "raw_evidence_type": "ACTUAL_RUN",
    }
