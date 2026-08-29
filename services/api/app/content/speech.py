"""Simple-mode glossary + speakable text helpers for walkthroughs."""

from __future__ import annotations

import re

GLOSSARY: dict[str, str] = {
    "anomaly": "a row that does not look like the usual traffic",
    "anomalies": "rows that do not look like the usual traffic",
    "xgboost": "a team of decision trees that take turns fixing leftover mistakes",
    "autoencoder": "a neural net that tries to photocopy a row through a tiny doorway",
    "gan": "a forger network and a detective network that train against each other",
    "gans": "forger-and-detective networks that train against each other",
    "discriminator": "the detective half of a GAN that scores 'does this look real?'",
    "generator": "the forger half of a GAN that draws fake rows from noise",
    "reconstruction": "how wrong the photocopy is compared with the original row",
    "threshold": "the fence you move to call a score an attack",
    "recall": "of the real attacks, how many you caught",
    "precision": "of the alarms you raised, how many were real attacks",
    "accuracy": "overall fraction of rows you labeled correctly",
    "auc": "a single score for how well you rank attacks above normals across all fences",
    "roc": "the curve of catch-rate versus false-alarm-rate as you move the fence",
    "kdd99": "the classic labeled network-connection table used in the labs",
    "nsl-kdd": "a cleaned cousin of KDD99 used in the assessment",
    "one-hot": "turning a category word into several yes/no columns",
    "latent": "the short secret code in the middle of an autoencoder",
    "bottleneck": "the tiny middle layer the autoencoder must squeeze through",
    "dropout": "randomly hiding pieces during training so the net does not memorize",
    "imbalance": "when attacks and normal rows are not a fair 50/50 split",
    "gpu": "the accelerator card that can scan many tree splits at once",
    "rapids": "NVIDIA's GPU data-science libraries used with XGBoost in Lab 1",
    "confusion matrix": "the four-box scoreboard of caught, missed, false alarm, and correctly ignored",
}

# Terms we refuse in simple-mode lecture bodies unless immediately glossed.
JARGON_BLOCKLIST = (
    "nash equilibrium",
    "wasserstein",
    "heteroskedastic",
    "backpropagation through time",
    "radix sort",
    "parallel prefix",
)

_HEADING_NUM = re.compile(r"^\d+(\.\d+)*\s+")
_DOUBLE_Q = re.compile(r"\?\.")
_ARROWS = re.compile(r"\s*→\s*|->|=>")
_SLASH = re.compile(r"(?<!\w)/(?!\w)")


def humanize_title(title: str) -> str:
    t = _HEADING_NUM.sub("", title or "").strip()
    t = t.replace("\u000b", " ")
    return t


def speakable(text: str) -> str:
    t = text or ""
    t = _ARROWS.sub(" then ", t)
    t = t.replace("=", " equals ")
    t = re.sub(r"(\d+)\s*/\s*(\d+)", r"\1 of \2", t)
    t = _SLASH.sub(" or ", t)
    t = _DOUBLE_Q.sub("?", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


def gloss_once(text: str, already: set[str]) -> str:
    """Insert first-mention glossary. Lowercase word matches only; skip proper nouns / parens."""

    def repl(m: re.Match[str]) -> str:
        word = m.group(0)
        key = word.lower()
        if key in already:
            return word
        if word[:1].isupper():
            return word
        gloss = GLOSSARY.get(key)
        if not gloss:
            return word
        already.add(key)
        return f"{word} ({gloss})"

    keys = sorted(GLOSSARY, key=len, reverse=True)
    pattern = re.compile(r"\b(" + "|".join(re.escape(k) for k in keys) + r")\b")
    # Do not gloss inside existing parentheses
    parts = re.split(r"(\([^)]*\))", text)
    out = []
    for i, part in enumerate(parts):
        if part.startswith("(") and part.endswith(")"):
            out.append(part)
        else:
            out.append(pattern.sub(repl, part))
    return "".join(out)
