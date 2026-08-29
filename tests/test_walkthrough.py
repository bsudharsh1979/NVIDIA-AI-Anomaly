from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "services" / "api"))

from app.content.speech import JARGON_BLOCKLIST, gloss_once, humanize_title, speakable
from app.content.walkthrough import FRAMES, STAGE_CHAR_LIMIT, build_walkthrough, structure_signature

NOTEBOOKS = {
    "Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb": 113,
    "Lab2-Network Anomaly Detection using Autoencoders.ipynb": 74,
    "Lab3-Anomaly Detection in Network Data using GANS.ipynb": 66,
    "Assessment.ipynb": 76,
}


def test_frames_for_every_notebook():
    for fn in NOTEBOOKS:
        assert fn in FRAMES
        fr = FRAMES[fn]
        for key in ("big_idea_simple", "big_idea_expert", "model_simple", "model_expert", "game_plan_simple", "game_plan_expert", "remember_simple", "remember_expert", "sections", "concepts"):
            assert fr[key], (fn, key)


def test_lecture_order_and_parity():
    for fn, n in NOTEBOOKS.items():
        simple = build_walkthrough(fn, n, "simple")
        expert = build_walkthrough(fn, n, "expert")
        assert simple["structure"][0] == "big_idea"
        assert simple["structure"][1] == "model"
        assert "concept" in simple["structure"]
        assert "game_plan" in simple["structure"]
        assert "stage" in simple["structure"]
        assert simple["structure"][-1] == "remember"
        assert structure_signature(simple) == structure_signature(expert)
        assert simple["depth"] == "simple"
        assert expert["depth"] == "expert"


def test_stage_ranges_cover_all_cells():
    for fn, n in NOTEBOOKS.items():
        w = build_walkthrough(fn, n, "simple")
        covered = set()
        for s in w["steps"]:
            if s["kind"] != "stage":
                continue
            assert s["cell_end"] >= s["cell_start"]
            # never per-cell stages as the only coverage (range width can be 1 only as leftover)
            covered.update(range(s["cell_start"], s["cell_end"] + 1))
        assert covered == set(range(n)), (fn, sorted(set(range(n)) - covered))
        assert w["n_stages"] < n / 3


def test_stage_compression_bound():
    for fn, n in NOTEBOOKS.items():
        w = build_walkthrough(fn, n, "simple")
        for s in w["steps"]:
            if s["kind"] == "stage":
                # bound is on pre-gloss body; spoken may grow from glossary
                assert len(s["text"]) <= STAGE_CHAR_LIMIT + 80, (fn, s["title"], len(s["text"]))


def test_no_heading_numbers_or_double_punct():
    for fn, n in NOTEBOOKS.items():
        w = build_walkthrough(fn, n, "simple")
        for s in w["steps"]:
            assert not s["title"][:1].isdigit() or not s["title"].split()[0].replace(".", "").isdigit()
            assert "?." not in s["spoken"]
            assert "→" not in s["spoken"]


def test_humanize_and_speakable():
    assert humanize_title("2.3.4.1 Training") == "Training"
    t = speakable("A → B and 3/4 and x = 1 and a/b?.")
    assert "then" in t
    assert "of" in t
    assert "equals" in t
    assert "?." not in t


def test_simple_jargon_blocklist():
    for fn, n in NOTEBOOKS.items():
        w = build_walkthrough(fn, n, "simple")
        blob = " ".join(s["text"].lower() for s in w["steps"])
        for term in JARGON_BLOCKLIST:
            assert term not in blob, (fn, term)


def test_glossary_once_only():
    already: set[str] = set()
    t1 = gloss_once("an autoencoder copies a row", already)
    t2 = gloss_once("another autoencoder later", already)
    assert "photocopy" in t1 or "tiny doorway" in t1
    assert t2.count("(") == 0
    # skip proper nouns and existing parens
    already2: set[str] = set()
    skipped = gloss_once("Autoencoder (already explained) and later autoencoder", already2)
    assert skipped.startswith("Autoencoder (already explained)")


def test_simple_glossary_applied():
    w = build_walkthrough(list(NOTEBOOKS)[0], 113, "simple")
    assert w["glossary_terms"]
    # each glossed term appears as "(definition" at most once across bodies
    blob = " ".join(s["text"] for s in w["steps"])
    for term in w["glossary_terms"]:
        assert blob.lower().count(f"{term} (") <= 1


def test_command_family_once():
    w = build_walkthrough(list(NOTEBOOKS)[0], 113, "simple")
    taught = w["taught_command_families"]
    assert len(taught) == len(set(taught))
