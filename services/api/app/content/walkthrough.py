"""Audio lecture walkthroughs: identical step skeleton for simple (default) and expert."""

from __future__ import annotations

import re
from typing import Any

from app.content.knowledge import all_concepts
from app.content.speech import JARGON_BLOCKLIST, GLOSSARY, gloss_once, humanize_title, speakable

STAGE_CHAR_LIMIT = 620

COMMAND_FAMILIES = (
    ("one-hot / get_dummies", re.compile(r"get_dummies|one-hot|one_hot", re.I)),
    ("gpu_hist", re.compile(r"gpu_hist|tree_method", re.I)),
    ("MinMaxScaler", re.compile(r"MinMaxScaler|fit_transform|scaler", re.I)),
    ("xgb.train / DMatrix", re.compile(r"xgb\.train|DMatrix", re.I)),
    ("autoencoder.fit on x", re.compile(r"autoencoder|\.fit\(|reconstruction", re.I)),
    ("percentile cut", re.compile(r"percentile", re.I)),
    ("LabelEncoder", re.compile(r"LabelEncoder|normal_idx", re.I)),
    ("train_test_split", re.compile(r"train_test_split", re.I)),
    ("discriminator.trainable", re.compile(r"trainable", re.I)),
)

LAB1 = "Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb"
LAB2 = "Lab2-Network Anomaly Detection using Autoencoders.ipynb"
LAB3 = "Lab3-Anomaly Detection in Network Data using GANS.ipynb"
ASSESS = "Assessment.ipynb"

FRAMES: dict[str, dict[str, Any]] = {
    LAB1: {
        "title": "GPU XGBoost on KDD99",
        "concepts": ["kdd99", "xgboost", "gpu-hist", "accuracy", "class-imbalance"],
        "big_idea_simple": (
            "The hook is a table of network conversations and a promise: a team of trees on a GPU "
            "can learn which rows look like known attacks. The business stake is simple. If you only "
            "cheer accuracy, a lazy always-normal guess looks brilliant while the one attack that "
            "matters walks through."
        ),
        "big_idea_expert": (
            "Lab 1 frames intrusion detection as supervised classification on KDD Cup 99 connection "
            "records: 41 features grouped into basic, content, and windowed traffic statistics, plus "
            "a label. The operational stake is that majority-class accuracy is a vanity metric under "
            "skew, so the lab forces AUC and a confusion matrix before anyone celebrates."
        ),
        "model_simple": (
            "Picture a night clerk logging every visitor: how long they stayed, which door they used, "
            "how busy the hallway was. Some visitors are already tagged as trouble. XGBoost is a team "
            "of decision trees that take turns fixing leftover mistakes. The GPU is a very fast clerk "
            "who can try more tree recipes before morning. One-hot encoding turns words like tcp into "
            "yes-or-no columns. The trees never run in this app — we only walk the recipe."
        ),
        "model_expert": (
            "The Lab 1 system is a RAPIDS-backed XGBoost trainer. Categorical fields "
            "(protocol_type, service, flag, land, logged_in, is_host_login, is_guest_login) are "
            "dummy-coded; rows are split; DMatrix carries X and y; tree_method=gpu_hist selects the "
            "GPU histogram algorithm. Binary:logistic first (normal versus anomalous), then a "
            "multi-class exercise on the original encoded families. Evaluation is AUC, accuracy, and "
            "the four-box matrix. gpu_hist changes wall-clock budget, not the boosting math."
        ),
        "game_plan_simple": (
            "First we meet the table and widen the word-columns. Then we train a yes-or-no attack "
            "model on the GPU path, and we refuse to trust accuracy alone. Then we stare at skew. "
            "Finally we try naming the attack family, not just shouting 'weird'."
        ),
        "game_plan_expert": (
            "Arc: ingest and dummy-code KDD99, fit a GPU binary booster, evaluate with ranking and "
            "the confusion matrix, then treat skew as a first-class threat, then transfer the same "
            "trainer to multi-class labels. Every later lab is a response to what this supervised "
            "path cannot see — unlabeled or never-seen families."
        ),
        "remember_simple": (
            "Accuracy can look perfect while attacks slip through. Always ask what a lazy always-normal "
            "guess would have scored, and look at the four-box scoreboard."
        ),
        "remember_expert": (
            "The durable claim is not a KDD99 leaderboard number. It is that supervised GPU boosting "
            "is a fast taxonomy learner whose reported accuracy is untrustworthy under skew without "
            "AUC and the confusion matrix."
        ),
        "sections": [
            (0, 3, "The table and the promise", "A labeled connection table is how the course starts the SOC story."),
            (4, 13, "Load and reshape the dump", "They load KDD99 and already hint the mix may not be a fair 50/50."),
            (14, 26, "Make words into numbers", "Seven categoricals become yes-or-no columns so trees can split."),
            (27, 56, "GPU trees take turns", "gpu_hist is the speed knob. Deeper trees need a leash."),
            (57, 80, "Refuse accuracy theater", "AUC, the four-box, and feature inspection are the real report."),
            (81, 88, "Skew changes the story", "A high accuracy can be a dummy. Rare attacks make that obvious."),
            (89, 107, "Name the family", "Multi-class asks which attack, not only whether the row is odd."),
            (108, 112, "What this lab cannot do", "Known labels only. Zero-days wait for Lab 2 and Lab 3."),
        ],
    },
    LAB2: {
        "title": "Deep autoencoder on KDD99",
        "concepts": ["autoencoder", "reconstruction-error", "dropout", "threshold", "kmeans-latent"],
        "big_idea_simple": (
            "What if nobody labeled the new worm? The hook is a photocopy machine with a tiny doorway. "
            "Normal rows sneak through and come back looking the same. Odd rows come back smudged. "
            "The smudge is the alarm. The business stake is analyst time: you cannot tag every packet."
        ),
        "big_idea_expert": (
            "Lab 2 switches from supervised taxonomy learning to a reconstruction model trained on "
            "features, not labels. The operational stake is zero-day and labeling cost: deviation "
            "from a learned normal manifold is the score, and a threshold plus ROC become the policy."
        ),
        "model_simple": (
            "Imagine stuffing a poster through a mail slot and redrawing it on the other side. "
            "The autoencoder is that trick: an encoder squeezes a row into a short code, a decoder "
            "tries to rebuild it. Training studies the rows themselves. Dropout hides random pieces "
            "during practice so the net does not memorize. The fence you later move is the threshold, "
            "not Lab 1's 0.5 probability."
        ),
        "model_expert": (
            "A Keras encoder-decoder with a narrow latent, ReLU hidden stacks, MSE reconstruction, "
            "and Adam. Fit is on x_train. Dropout is on at train and off at validation, so train loss "
            "can exceed val loss without implying leakage. Scores are per-row reconstruction errors; "
            "Lab 2's notebook narrative cites separated means on the order of 0.004 versus 0.05 as "
            "EXPECTED_RESULT when quoted from that notebook. Thresholding uses TPR versus FPR, not "
            "binary:logistic's 0.5. Later, k-means on predicted-anomaly latents is a labeling aid."
        ),
        "game_plan_simple": (
            "Scale the table to a 0-to-1 ruler (train only). Build the squeeze and the unsqueeze. "
            "Train on rows. Read the photocopy errors. Slide the fence. Then pile similar alerts "
            "so an expert can name bowls, not every seed."
        ),
        "game_plan_expert": (
            "MinMax fit on train, build encoder then decoder, compile and fit on features, inspect "
            "curves (dropout story), score reconstruction, choose an operating point from the ROC "
            "family of trade-offs, then cluster latents of predicted anomalies for SME review."
        ),
        "remember_simple": (
            "The alarm is how wrong the photocopy is — and 0.5 from the tree lab is the wrong fence "
            "to copy onto that error."
        ),
        "remember_expert": (
            "Reconstruction error is a one-class score in feature units. The durable mistakes are "
            "training on a contaminated mix, leaking the scaler, and stealing a probability threshold "
            "from Lab 1."
        ),
        "sections": [
            (0, 14, "Why labels are not enough", "Zero-day and labeling cost push us off the supervised-only path."),
            (15, 39, "Build the photocopy machine", "Encoder, decoder, compile, fit on x. Dropout can invert the loss curves."),
            (40, 51, "Smudge becomes a score", "Reconstruction error is the detector, not a class name."),
            (52, 60, "Move the fence on purpose", "TPR versus FPR is a business choice. 0.5 is the wrong unit."),
            (61, 73, "Ask an expert about piles", "k-means on latents is a labeling shortcut, not multi-class proof."),
        ],
    },
    LAB3: {
        "title": "GAN detector on normals",
        "concepts": ["gan", "gan-loop", "discriminator", "gan-percentile", "gan-failures"],
        "big_idea_simple": (
            "When the cloud of normal rows is a weird shape, a photocopy machine may fail. The hook "
            "is a forger and a detective training against each other on honest traffic only. The "
            "business stake is a detector that can say 'not like our regulars' without a labeled catalog."
        ),
        "big_idea_expert": (
            "Lab 3 poses GANs when PCA or autoencoders prefer correlated, Gaussian-like tables. "
            "Training is a fake-versus-real game on normal packets. At test time the discriminator "
            "score is the anomaly signal, with a percentile cut that silently assumes the contamination "
            "rate of the mix they built."
        ),
        "model_simple": (
            "The generator is a forger drawing fake rows from dice rolls. The discriminator is a "
            "detective scoring 'does this look real?'. They take turns. When the forger practices, "
            "the detective's brain is locked so the grade updates the forger. Later, a low detective "
            "score means 'not a regular'. If last week's dump was 1 percent attacks, they cut the "
            "worst 1 percent of scores — that shortcut breaks when the mix changes."
        ),
        "model_expert": (
            "G maps noise through tanh into feature space; D is a sigmoid real/fake classifier. "
            "The stacked GAN freezes D (trainable equals False) so BCE targeting 1 updates G. "
            "Training is on normals only. Detection uses the low tail of D-scores; percentile(results, 1) "
            "matches a constructed 1 percent test mix. Assessment slides name mode collapse, vanishing "
            "gradients, and that SGD was not designed for Nash — WGAN is recap, not this notebook's code."
        ),
        "game_plan_simple": (
            "Meet the same table, then build the forger, then the detective, then the stacked game "
            "with a frozen detective during the forger's turn. Train. Read the scores. Cut a tail. "
            "Judge with a four-box and a curve — and remember the cut assumed the mix."
        ),
        "game_plan_expert": (
            "Preprocess, define G and D, assemble the frozen-D GAN step, set a tiny learning rate, "
            "train, inspect schematic losses, convert D-scores into a percentile detector, then "
            "evaluate. Keep Defence-GAN (assessment slide) out of the implementation claim."
        ),
        "remember_simple": (
            "The 1 percent cut is not magic. It copies last week's mix. If this week's dump is different, "
            "you miss attacks or drown in sirens."
        ),
        "remember_expert": (
            "A D-score detector is only as honest as D's training and the contamination assumption "
            "behind the percentile. Collapse or a mix shift silently invalidates the operating point."
        ),
        "sections": [
            (0, 20, "Same table, new reason", "GAN is offered when photocopy methods want nicer, more Gaussian clouds."),
            (21, 43, "Forger, detective, freeze", "Fake versus real labels only. Freeze D when G takes its turn."),
            (44, 50, "Low score means odd", "The worst slice of D-scores is the alarm — sized like the mix you built."),
            (51, 65, "Judge the shortcut", "Confusion matrix and ROC still apply. Failure modes live on the recap slides."),
        ],
    },
    ASSESS: {
        "title": "NSL-KDD assessment",
        "concepts": ["nsl-kdd", "assessment-gates", "minmax", "multiclass", "autoencoder"],
        "big_idea_simple": (
            "Can you take the tree team and the photocopy machine to a cleaned cousin of KDD99? "
            "The hook is NSL-KDD: duplicates removed so you cannot memorize repeats. The business "
            "stake is transfer — plus two classroom stamps that are not the same as catching rare families."
        ),
        "big_idea_expert": (
            "The assessment is a transfer task onto NSL-KDD with duplicates removed and difficulty "
            "resampling that makes unsupervised classification slightly harder. Competency gates are "
            "XGBoost accuracy above 95 percent and autoencoder accuracy above 90 percent. FIXME cells "
            "stay unsolved here; this platform never executes them."
        ),
        "model_simple": (
            "You reuse the same two machines. Multi-class GPU trees must be told how many name-tags "
            "exist. The photocopy machine still studies rows, with a baby-step learning rate around "
            "0.0001, and a ruler fit only on the practice rows. The check cell stamps two accuracies. "
            "You still owe a defense of the four-box, especially for rare families."
        ),
        "model_expert": (
            "Task sequence: select data, set XGB params (gpu_hist, multi:softmax, num_class), train, "
            "confusion matrix, then AE hyperparameters near 1e-4, encoder, decoder, fit, reconstruction, "
            "threshold (Youden-style), then the score check. Scaler.fit belongs on train only. NSL-KDD "
            "is not the Lab 1 pickle. Gates are competency checks, not per-class SLOs."
        ),
        "game_plan_simple": (
            "Read why this dump is different. Fill the tree settings and the four-box. Build both "
            "halves of the photocopy machine. Choose a fence from catch-rate versus false-alarm-rate. "
            "Then look at the stamps — and write a defense, not a victory lap."
        ),
        "game_plan_expert": (
            "Preparation is given. Tasks 1–4 close the supervised GPU path. Tasks 5–10 close the "
            "reconstruction path with an explicit threshold policy. Task 11 is the gate. Credit cells "
            "are classroom logistics, not science."
        ),
        "remember_simple": (
            "Passing 95 and 90 percent is a classroom stamp. You still have to say whether rare "
            "attacks were caught and whether the ruler leaked."
        ),
        "remember_expert": (
            "Transfer plus two accuracy gates. The durable defense names NSL-KDD, train-only scaling, "
            "the threshold rule, and the minority-class gap those gates allow."
        ),
        "sections": [
            (0, 17, "A cleaned cousin", "NSL-KDD drops duplicates. Do not reuse the Lab 1 pickle as proof."),
            (18, 34, "GPU trees, many name-tags", "Set gpu_hist and multi-class params, then the four-box."),
            (35, 65, "Photocopy path again", "Encoder, decoder, 1e-4-ish steps, reconstruction, then a chosen fence."),
            (66, 75, "Stamps are not the whole story", "Gates can pass while U2R never rings. Defend the matrix."),
        ],
    },
}


def _frame_for(filename: str) -> dict[str, Any]:
    if filename in FRAMES:
        return FRAMES[filename]
    for key, fr in FRAMES.items():
        if filename.startswith(key.split("-")[0]) or key.startswith(filename.split("-")[0]):
            return fr
    # Fallback: first frame
    return next(iter(FRAMES.values()))


def _clip_stage(text: str) -> str:
    t = " ".join((text or "").split())
    if len(t) <= STAGE_CHAR_LIMIT:
        return t
    cut = t[: STAGE_CHAR_LIMIT - 1]
    if " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut


def _summarize_if_table(text: str) -> str:
    if "TABLES:" in text or re.search(r"\|.+\|", text):
        return "A table lives here. We summarize: compare the labeled columns, do not read every cell aloud."
    return text


def _teach_command_once(text: str, taught: set[str]) -> str:
    extra = []
    for name, pat in COMMAND_FAMILIES:
        if name in taught:
            continue
        if pat.search(text):
            taught.add(name)
            extra.append(f"This is the one time we teach the {name} family in this walkthrough.")
    if extra:
        return text + " " + " ".join(extra)
    return text


def _concept_map() -> dict[str, dict]:
    return {c["id"]: c for c in all_concepts()}


def build_walkthrough(filename: str, n_cells: int, depth: str = "simple") -> dict[str, Any]:
    depth = "expert" if depth == "expert" else "simple"
    fr = _frame_for(filename)
    concepts = _concept_map()
    already: set[str] = set()
    taught: set[str] = set()
    steps: list[dict[str, Any]] = []

    def add(kind: str, title: str, body: str, cell_start: int | None = None, cell_end: int | None = None, crux: str = "") -> None:
        title_h = humanize_title(title)
        body = _summarize_if_table(body)
        body = _teach_command_once(body, taught)
        if kind == "stage":
            body = _clip_stage(body)
        if depth == "simple":
            body = gloss_once(body, already)
        spoken = speakable(f"{title_h}. {body}")
        # Never read the heading twice: spoken starts with title once.
        if spoken.lower().count(title_h.lower()) > 1:
            spoken = speakable(body)
        steps.append(
            {
                "kind": kind,
                "title": title_h,
                "text": body,
                "spoken": spoken,
                "cell_start": cell_start,
                "cell_end": cell_end,
                "stage_crux": crux,
                "chars": len(spoken),
            }
        )

    add("big_idea", "The big idea", fr["big_idea_expert"] if depth == "expert" else fr["big_idea_simple"])
    add("model", "The model", fr["model_expert"] if depth == "expert" else fr["model_simple"])
    for cid in fr["concepts"]:
        c = concepts.get(cid) or {"name": cid, "school": "", "research": "", "analogy": ""}
        if depth == "simple":
            body = f"{c.get('school') or c.get('summary') or ''} Analogy: {c.get('analogy') or c.get('school') or ''}"
        else:
            body = c.get("research") or c.get("engineer") or c.get("summary") or ""
        add("concept", c.get("name") or cid, body)
    add("game_plan", "The game plan", fr["game_plan_expert"] if depth == "expert" else fr["game_plan_simple"])

    last = n_cells - 1 if n_cells else 0
    covered = set()
    for start, end, title, crux in fr["sections"]:
        end = min(end, last)
        start = min(start, end)
        body = crux + " " + ("This stage covers the section as a range, never cell by cell." )
        add("stage", title, body, start, end, crux)
        covered.update(range(start, end + 1))
    missing = [i for i in range(n_cells) if i not in covered]
    if missing:
        # Guarantee full coverage with one catch-all range if a notebook grew.
        add(
            "stage",
            "Remaining cells in this notebook",
            "These leftover cells stay in one range so the lecture never goes per-cell.",
            missing[0],
            missing[-1],
            "Coverage patch so every cell belongs to a stage.",
        )

    add("remember", "The one thing to remember", fr["remember_expert"] if depth == "expert" else fr["remember_simple"])

    kinds = [s["kind"] for s in steps]
    return {
        "file": filename,
        "title": humanize_title(fr["title"]),
        "depth": depth,
        "default_depth": "simple",
        "steps": steps,
        "structure": kinds,
        "n_cells": n_cells,
        "n_stages": sum(1 for s in steps if s["kind"] == "stage"),
        "glossary_terms": sorted(already) if depth == "simple" else [],
        "taught_command_families": sorted(taught),
    }


def structure_signature(payload: dict[str, Any]) -> list[tuple[str, str, int | None, int | None]]:
    return [(s["kind"], s["title"], s.get("cell_start"), s.get("cell_end")) for s in payload["steps"]]


def simple_has_blocked_jargon(payload: dict[str, Any]) -> list[str]:
    hits = []
    blob = " ".join(s["text"].lower() for s in payload["steps"])
    for term in JARGON_BLOCKLIST:
        if term in blob and term.split()[0] not in (payload.get("glossary_terms") or []):
            # allowed if immediately glossed — blocklist terms should not appear unglossed
            if f"{term} (" not in blob:
                hits.append(term)
    return hits
