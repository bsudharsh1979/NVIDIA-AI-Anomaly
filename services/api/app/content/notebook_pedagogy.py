"""Cell-level teaching notes. Never executes code."""

from __future__ import annotations

import re


def pedagogy_for_cell(filename: str, index: int, cell_type: str, source: str) -> dict:
    src = source or ""
    low = src.lower()
    why = "Supports the lab's narrative or computation."
    happens = "This cell is educational source. Stored outputs, if any, are EXPECTED_RESULT from the original notebook — not a live run here."
    verify = "Read the cell and its COURSE_SOURCE locator; do not execute."
    failure = "If you run this outside the DLI environment, GPU XGBoost, Keras versions, or data paths may fail."
    modify = "Predict the effect of a small change first, then discuss with the tutor. The platform will not execute the change."
    plain = _plain(cell_type, src)
    line_by_line = _line_by_line(src)

    if cell_type == "markdown":
        why = "Frames the learning objective, definition, or transition."
        happens = "No code runs. Claims in markdown are COURSE_SOURCE."
        if src.strip().startswith("#"):
            why = "Section heading — use it to navigate the concept graph."
    else:
        if "get_dummies" in src:
            why = "XGBoost needs numeric inputs; one-hot expands categoricals."
            happens = "Expect wider tables (e.g. protocol_type_tcp)."
        if "train_test_split" in src:
            why = "Hold out data so metrics are not purely training memorization."
        if "MinMaxScaler" in src or "fit_transform" in src:
            why = "Deep nets in later labs want [0,1] features; fit on train only."
            failure = "Fitting on test leaks distribution information (assessment warning)."
        if "xgb.train" in src or "DMatrix" in src:
            why = "Actual XGBoost training API used in Lab 1 / assessment."
            happens = "Would train if executed in a RAPIDS/GPU environment. Blocked here."
        if "tree_method" in src or "gpu_hist" in src:
            why = "Enables GPU histogram algorithm as taught in Lab 1."
        if "confusion_matrix" in src:
            why = "Shows TP/FP/FN/TN, not just accuracy."
        if "roc_auc" in src or "roc_curve" in src:
            why = "Ranking quality across thresholds; Lab 1 says useful under imbalance."
        if "autoencoder" in low or "latent_encoding" in src or "Model(" in src:
            why = "Defines encoder/decoder graph in Keras."
        if "fit(" in src and "x_train" in src:
            why = "Optimization loop. AE should target x_train, XGB uses labels via DMatrix."
        if "reconstruction" in low or "recon_score" in src:
            why = "Turns decode error into an anomaly score."
        if "percentile" in src:
            why = "Lab 3 operating point assuming ~1% contamination."
        if "discriminator.trainable" in src:
            why = "Freeze D so GAN BCE targeting 1 updates G only."
        if src.strip().startswith("!") or "nvidia-smi" in src:
            why = "Observability / preprocess shell. Never auto-run."
            failure = "Blocked: shell cells are data, not instructions."
        if "FIXME" in src or "####" in src:
            why = "Assessment blank. Do not reveal a canned 'correct' patch unless in assessment grading mode after an attempt."
            happens = "Learner must fill this; stored solutions are not executed."

    business = _business(filename, src)
    return {
        "plain_english": plain,
        "plain": plain,
        "line_by_line": line_by_line,
        "why_this_exists": why,
        "why": why,
        "business_impact": business,
        "business": business,
        "what_should_happen": happens,
        "should": happens,
        "how_to_verify": verify,
        "verify": verify,
        "common_failure": failure,
        "failure": failure,
        "try_modifying": modify,
        "commands": _commands(src),
        "blocked_execution": True,
        "never_execute": True,
        "execution_blocked": True,
    }


def _business(filename: str, src: str) -> str:
    low = (src or "").lower()
    name = filename.lower()
    if "accuracy" in low and "auc" not in low:
        return "A pretty accuracy number can hide missed attacks and still pass a slide review."
    if "confusion" in low or "roc" in low or "threshold" in low:
        return "The operating point decides how many analysts you burn per true catch."
    if "gpu" in low or "tree_method" in low:
        return "Faster training buys more trials in a fixed meeting-to-meeting budget — not a promised AUC."
    if "minmax" in low or "scaler" in low:
        return "A leaked scaler makes a demo look better than the SOC will ever see."
    if "gan" in name or "discriminator" in low or "percentile" in low:
        return "A copied 1% cut fails the week the attack mix changes — pages go quiet or explode."
    if "autoencoder" in low or "recon" in low:
        return "Reconstruction is a cheap way to flag 'unlike normal' when you cannot afford labels for every family."
    if "nsl" in low or "assessment" in name:
        return "Gates are classroom stamps. Customers still care whether rare families were caught."
    if src.strip().startswith("!") or "nvidia-smi" in low:
        return "Shell checks belong in a lab VM, not in an automated pipeline pointed at production."
    return "This cell is how a SOC story becomes a metric, a model, or a decision — not a number to quote without its evidence type."


def _plain(cell_type: str, src: str) -> str:
    if cell_type == "markdown":
        text = re.sub(r"<[^>]+>", "", src)
        text = re.sub(r"!\[.*?\]\(.*?\)", "[figure]", text)
        return text.strip()[:1200] or "Markdown cell."
    lines = [ln for ln in src.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    if not lines:
        return "Comment-only or empty code cell (educational)."
    return "Python that would " + "; ".join(ln.strip()[:80] for ln in lines[:6])


def _line_by_line(src: str) -> list[dict]:
    out = []
    for i, ln in enumerate(src.splitlines()[:80]):
        if not ln.strip():
            continue
        out.append({"line": i + 1, "code": ln, "note": _note_line(ln)})
    return out


def _note_line(ln: str) -> str:
    s = ln.strip()
    if s.startswith("#"):
        return "Comment — teaching intent, not executed logic."
    if s.startswith("import") or s.startswith("from "):
        return "Dependency import; environment-specific."
    if "get_dummies" in s:
        return "One-hot encode categoricals."
    if "train_test_split" in s:
        return "Create train/test partitions."
    if "LabelEncoder" in s:
        return "Map string labels to integers."
    if "DMatrix" in s:
        return "Wrap features/labels for XGBoost."
    if "gpu_hist" in s:
        return "GPU histogram tree method."
    if "MinMaxScaler" in s:
        return "Scale to [0,1]; watch leakage."
    if "Dense(" in s:
        return "Fully connected Keras layer."
    if "dropout" in s.lower():
        return "Regularization; off at validation."
    if "trainable" in s:
        return "Controls which GAN player updates."
    if s.startswith("!"):
        return "Shell magic — blocked in this platform."
    return "See surrounding markdown for why this line exists."


def _commands(src: str) -> list[str]:
    cmds = []
    for ln in src.splitlines():
        t = ln.strip()
        if t.startswith("!") or t.startswith("%"):
            cmds.append(t)
        if "pickle" in t:
            cmds.append("pickle")
    return cmds[:20]
