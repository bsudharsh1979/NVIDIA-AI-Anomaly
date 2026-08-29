"""Generate a large source-grounded question bank (no single LLM dump)."""

from __future__ import annotations

from app.content.knowledge import MISCONCEPTIONS, all_concepts

KINDS = {
    "recall": 1,
    "application": 3,
    "troubleshoot": 4,
    "compare": 3,
    "architecture": 5,
    "notebook": 3,
    "assessment": 6,
}


def _src(c: dict) -> dict:
    return (c.get("sources") or [{"source_type": "course", "file": "unknown"}])[0]


def generate_questions() -> list[dict]:
    qs: list[dict] = []
    n = 0

    def add(**kwargs):
        nonlocal n
        n += 1
        qid = kwargs.pop("id", f"q{n:04d}")
        qs.append({"id": qid, **kwargs})

    for c in all_concepts():
        src = _src(c)
        add(
            id=f"rec-{c['id']}",
            kind="recall",
            bloom=1,
            concept_id=c["id"],
            stem=f"In this NVIDIA DLI course, which statement best matches **{c['name']}**?",
            options=[
                c["summary"],
                "It is the NVIDIA NIM inference microservice for LLMs.",
                "It is Kubernetes HPA scaling on GPU utilization.",
                "It is Dynamo KV-aware routing between prefill and decode workers.",
            ],
            answer=0,
            explanation=c["engineer"][:600],
            why_wrong={
                "1": "NIM/LLM serving is a different NVIDIA course; this repo teaches anomaly detection.",
                "2": "HPA/KEDA are not in the supplied notebooks.",
                "3": "Disaggregated inference is not this workshop.",
            },
            source=src,
        )
        add(
            id=f"eng-{c['id']}",
            kind="application",
            bloom=3,
            concept_id=c["id"],
            stem=f"You must explain **{c['name']}** to a peer in Engineer Mode. Which operational takeaway is aligned to the supplied material?",
            options=[
                c["engineer"][:180] + ("…" if len(c["engineer"]) > 180 else ""),
                "Always report only training accuracy on the full unlabeled dump.",
                "Execute kubectl apply from the notebook automatically.",
                "Treat twin numbers as ACTUAL_RUN KDD99 leaderboard scores.",
            ],
            answer=0,
            explanation="Engineer takeaways must stay inside course artifacts and evidence labels.",
            why_wrong={
                "1": "The labs split data and warn about misleading accuracy.",
                "2": "Notebooks are educational; this platform never auto-executes shell/k8s.",
                "3": "Simulations are SIMULATED_RESULT.",
            },
            source=src,
        )
        add(
            id=f"depth-{c['id']}",
            kind="recall",
            bloom=2,
            concept_id=c["id"],
            stem=f"School-mode analogy: {c['school'][:160]}… Which concept is being introduced?",
            options=[c["name"], "Prefill vs decode", "Envoy AI Gateway", "Grove PodClique"],
            answer=0,
            explanation=c["summary"],
            why_wrong={
                "1": "Prefill/decode belong to LLM inference courses.",
                "2": "Not in this repository's notebooks.",
                "3": "Not in this repository's notebooks.",
            },
            source=src,
        )

    pairs = [
        ("xgboost", "autoencoder", "Uses labels at train time vs reconstructs without y.", "Lab 1 is supervised trees; Lab 2 AE fit uses x_train as target."),
        ("autoencoder", "gan", "MSE reconstruction vs discriminator realness score.", "Lab 3 explicitly contrasts GAN with compressing+reconstruction."),
        ("accuracy", "auc-roc", "Single-threshold correctness vs ranking across thresholds.", "Lab 1: accuracy misleading; AUC still informative under imbalance."),
        ("one-hot", "entity-embedding", "Wide 0/1 columns vs learned dense vectors.", "Lab 1 notebooks one-hot; Lab 2 slides show embeddings."),
        ("kdd99", "nsl-kdd", "Original dump vs duplicates removed + difficulty resampling.", "Assessment cell on NSL-KDD differences."),
        ("binary-logistic", "multiclass", "normal vs all attacks vs predicting attack type.", "Lab 1 two approaches; assessment is multi-class XGB."),
        ("gpu-hist", "rapids", "One XGBoost param vs the GPU DS library suite.", "gpu_hist is XGBoost; RAPIDS is cuDF/cuML/etc."),
        ("threshold", "gan-percentile", "Youden/ROC cut vs contamination percentile on D-scores.", "Different labs, different operating-point stories."),
        ("supervised", "unsupervised", "Need labels vs train without labels.", "Zero-day motivation in Lab 2."),
        ("confusion-matrix", "auc-roc", "Use the 2x2, not a single ratio, to see FP vs FN.", "ROC slide definitions."),
    ]
    for a, b, dist, extra in pairs:
        add(
            id=f"cmp-{a}-{b}",
            kind="compare",
            bloom=3,
            concept_id=a,
            stem=f"What is the most important distinction between **{a}** and **{b}** in this course?",
            options=[
                dist,
                "They are identical terms for GPU memory bandwidth.",
                "Both require Kubernetes Gateway API.",
                "Both are only defined for images, never tabular packets.",
            ],
            answer=0,
            explanation=extra,
            why_wrong={
                "1": "Not a memory-bandwidth course.",
                "2": "No Gateway API in these notebooks.",
                "3": "KDD99 is tabular connection records.",
            },
            source=_src(next(x for x in all_concepts() if x["id"] == a)),
        )

    troubles = [
        ("acc-vs-auc", "Your binary model is 99% accurate but misses most attacks. What should you inspect first?",
         ["Class imbalance and recall/AUC, not accuracy alone", "Increase num_class to 99", "Disable one-hot encoding", "Switch evidence type to ACTUAL_RUN without new data"],
         0, "accuracy"),
        ("scaler-leak", "Test reconstruction errors look unrealistically good after you scaled using the full dataset including test rows. What leaked?",
         ["MinMaxScaler fit on train+test", "tree_method gpu_hist", "LabelEncoder on protocols", "Dropout at validation"],
         0, "minmax"),
        ("dropout-overfit-sign", "AE train MSE is higher than validation MSE. Lab 2's first explanation is:",
         ["Dropout is on during training and off at validation", "You definitely shuffled labels into X", "GPU is disabled", "AUC is defined wrong"],
         0, "dropout"),
        ("gan-labels", "GAN accuracy on attack families is poor even though D is confident. Lab 3 reminder:",
         ["The game is fake vs real, not DoS vs Probe", "You forgot num_class=23 on G", "You must one-hot the noise vector", "Use 0.5 reconstruction threshold on G(z)"],
         0, "gan"),
        ("percentile-universal", "You copied `percentile(results, 1)` but your new dump is 8% attacks. Typical failure:",
         ["Recall drops because the cut is too strict", "Adam learning rate becomes 10", "NSL-KDD duplicates return", "RAPIDS cuGraph is required"],
         0, "gan-percentile"),
        ("ae-uses-labels", "A teammate compiles the AE with y_train as the decode target (attack ids). Why is that off-lab?",
         ["The AE should reconstruct x_train, not predict labels", "Labels must be one-hot into gpu_hist", "You need Defence-GAN first", "Pickle cannot store le"],
         0, "autoencoder"),
        ("normal-idx", "Binary conversion used y==0 as normal and performance collapsed. Likely bug in Lab 2 encoder world:",
         ["normal. was integer 11, not 0", "protocol_type was the label", "AUC cannot be <1", "Max_depth must be 8"],
         0, "label-encoder"),
        ("freeze-both", "Generator loss never moves; you trained the stacked GAN with D trainable=True the whole time. What did Lab 3 set?",
         ["discriminator.trainable = False while training G", "Freeze G forever", "Remove dropout", "Set pct_anomalies=1"],
         0, "gan-loop"),
        ("kdd-is-nsl", "Assessment metrics disagree with Lab 1 pickle. First check:",
         ["You may be on NSL-KDD, not kddcup.data.corrected", "gpu_hist is banned on assessment", "One-hot is forbidden", "You must use 18 million rows"],
         0, "nsl-kdd"),
        ("more-depth-always", "max_depth=16, no extra regularization, train perfect, test confused. Lab 1 warning:",
         ["High depth increases overfit risk; regularize or reduce depth", "Always raise n_gpus with depth", "Switch to multi:softmax automatically", "Accuracy cannot overfit"],
         0, "xgb-params"),
    ]
    for mid, stem, opts, ans, cid in troubles:
        add(
            id=f"tr-{mid}",
            kind="troubleshoot",
            bloom=4,
            concept_id=cid,
            stem=stem,
            options=opts,
            answer=ans,
            explanation=next(m["distinction"] for m in MISCONCEPTIONS if m["id"] == mid),
            why_wrong={str(i): "Does not match the lab's diagnostic." for i in range(len(opts)) if i != ans},
            source=next(m["sources"][0] for m in MISCONCEPTIONS if m["id"] == mid),
        )

    notebook_qs = [
        ("nb-lab1-41", "Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb", 8, "feature-groups",
         "Lab 1 says each KDD row has how many independent variables plus a label?",
         ["41 independent + 1 label", "7 independent + 1 label", "18 million features", "Only protocol_type"], 0),
        ("nb-lab1-cats", "Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb", 15, "one-hot",
         "How many categorical fields does Lab 1 list for get_dummies?",
         ["7", "41", "23", "2"], 0),
        ("nb-lab1-split", "Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb", 21, "train-test-split",
         "Lab 1 train/test ratio described is:",
         ["75:25", "50:50", "90:10", "60:40"], 0),
        ("nb-lab1-obj", "Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb", 46, "xgb-params",
         "For binary XGBoost in Lab 1, objective should be:",
         ["binary:logistic", "multi:softmax only", "reg:squarederror", "rank:ndcg"], 0),
        ("nb-lab2-pct", "Lab2-Network Anomaly Detection using Autoencoders.ipynb", 5, "pct-anomalies",
         "Lab 2 asks you to try pct_anomalies of:",
         [".01 or .05", "0 or 1 only", "always 0.5", "23"], 0),
        ("nb-lab2-scale", "Lab2-Network Anomaly Detection using Autoencoders.ipynb", 13, "minmax",
         "Extra preprocessing vs Lab 1 before the deep AE:",
         ["Scale inputs to [0,1]", "Hash protocol_type", "Drop all traffic features", "Train LabelEncoder on test only"], 0),
        ("nb-lab2-fit", "Lab2-Network Anomaly Detection using Autoencoders.ipynb", 34, "autoencoder",
         "AE.fit in Lab 2 uses which targets?",
         ["x_train (reconstruct inputs)", "y_train attack ids", "dtrain DMatrix labels", "Generator noise"], 0),
        ("nb-lab2-11", "Lab2-Network Anomaly Detection using Autoencoders.ipynb", 45, "label-encoder",
         "Lab 2 states the encoded id for normal. is:",
         ["11", "0", "-1", "23"], 0),
        ("nb-lab3-train", "Lab3-Anomaly Detection in Network Data using GANS.ipynb", 19, "normal-only-train",
         "Lab 3 training set composition:",
         ["Only normal packets", "Only DoS", "Balanced 50/50", "NSL-KDD images"], 0),
        ("nb-lab3-per", "Lab3-Anomaly Detection in Network Data using GANS.ipynb", 49, "gan-percentile",
         "Lab 3 detection heuristic uses which percentile of scores (given ~1% attacks)?",
         ["Lowest 1%", "Median", "99th highest only", "Always 0.5 MSE"], 0),
        ("nb-as-nsl", "Assessment.ipynb", 8, "nsl-kdd",
         "Assessment dataset is:",
         ["NSL-KDD (UNB)", "ImageNet", "Only Stuxnet PCAP", "Criteo click logs"], 0),
        ("nb-as-lr", "Assessment.ipynb", 49, "adam",
         "Assessment hint for AE learning rate order of magnitude:",
         ["~1e-4 (10e-4)", "10.0", "0", "Exactly 0.5"], 0),
        ("nb-as-gate", "Assessment.ipynb", 67, "assessment-gates",
         "Final check cell asks for XGBoost accuracy and AE accuracy at least:",
         [">95% and >90%", ">50% and >50%", "AUC only", "Training loss < 1e-12"], 0),
        ("nb-lab1-gpu", "Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb", 42, "gpu-hist",
         "Lab 1: for GPU XGBoost it is best to use:",
         ["gpu_hist", "exact CPU only", "multi:softmax tree_method", "K-means"], 0),
        ("nb-lab3-tanh", "Lab3-Anomaly Detection in Network Data using GANS.ipynb", 24, "generator",
         "Lab 3 generator dense layers use which activation (as stated)?",
         ["tanh", "softmax", "relu only on D", "linear SVM"], 0),
    ]
    for qid, file, cell, cid, stem, opts, ans in notebook_qs:
        add(
            id=qid,
            kind="notebook",
            bloom=3,
            concept_id=cid,
            stem=stem,
            options=opts,
            answer=ans,
            explanation="Grounded in the cited notebook cell; open Notebook Studio to view source.",
            why_wrong={str(i): "Not what that cell states." for i in range(len(opts)) if i != ans},
            source={"source_type": "notebook", "file": file, "cell_index": cell},
        )

    arch = [
        ("arch-ae", "autoencoder", "Order the AE data flow.",
         ["input → encoder → latent → decoder → reconstruction → MSE score → threshold",
          "input → XGBoost → gpu_hist → DMatrix",
          "noise → D → G → kubectl",
          "pcap → NIM → KEDA"], 0),
        ("arch-gan", "gan-loop", "Order the Lab 3 GAN batch loop.",
         ["G(noise) → stack fake+real → train D → freeze D → train G toward label 1",
          "fit AE on y_train → ROC → gpu_hist",
          "one-hot → multi:softmax → Defence-GAN",
          "k-means → LabelEncoder → nvidia-smi"], 0),
        ("arch-xgb", "xgboost", "Which pipeline matches Lab 1 binary XGB?",
         ["encode categoricals → split → DMatrix → xgb.train → threshold 0.5 → AUC/CM",
          "MinMax → encoder/decoder → percentile 1%",
          "WGAN critic → NSL images → pix2pixHD",
          "Grove PodGang → Dynamo Planner"], 0),
        ("arch-kdd", "feature-groups", "Which grouping does Lab 1 use for the 41 inputs?",
         ["basic, content, statistical/traffic-window", "prefill, decode, KV", "G, D, critic", "TP, PP, DP"], 0),
        ("arch-assess", "assessment-gates", "Assessment architecture you must stand up:",
         ["NSL-KDD → multi-class GPU XGB + AE with reconstruction thresholding",
          "Only GAN percentile on KDD99",
          "Only feature importance plots",
          "Omniverse streaming"], 0),
    ]
    for qid, cid, stem, opts, ans in arch:
        add(
            id=qid,
            kind="architecture",
            bloom=5,
            concept_id=cid,
            stem=stem,
            options=opts,
            answer=ans,
            explanation="Architecture as taught in the DLI notebooks — not inference-serving stacks.",
            why_wrong={str(i): "Wrong stack for this course." for i in range(len(opts)) if i != ans},
            source=_src(next(x for x in all_concepts() if x["id"] == cid)),
        )

    # Expand application / troubleshoot / compare volume with concept-local scenarios
    for c in all_concepts():
        src = _src(c)
        add(
            id=f"app2-{c['id']}",
            kind="application",
            bloom=3,
            concept_id=c["id"],
            stem=f"A learner wants to run a digital twin about **{c['name']}**. Which evidence badge must the twin show?",
            options=["SIMULATED_RESULT", "ACTUAL_RUN", "EXTERNAL_RESEARCH only", "No badge is allowed"],
            answer=0,
            explanation="Twins are educational models unless you import measurements.",
            why_wrong={"1": "Actual runs come from imported files/telemetry.", "2": "Research mode is Perplexity, not the twin engine.", "3": "Evidence must be visible."},
            source=src,
        )
        add(
            id=f"diag-{c['id']}",
            kind="troubleshoot",
            bloom=4,
            concept_id=c["id"],
            stem=f"Someone quotes a number about **{c['name']}** with no page/cell. What does Course Mode require?",
            options=[
                "Refuse to treat it as established if it is not in supplied materials",
                "Silently fill from Wikipedia",
                "Run the notebook shell cells",
                "Mark it ACTUAL_RUN",
            ],
            answer=0,
            explanation="Course Mode uses slides, notebooks, notes, and imported evidence only.",
            why_wrong={"1": "Research Mode is explicit and labeled EXTERNAL_RESEARCH.", "2": "No auto execution.", "3": "That badge needs a real import."},
            source=src,
        )

    predict_items = [
        ("pr-acc", "class-imbalance", "Predict: 10_000 normal, 100 attacks, always-normal classifier accuracy is closest to:",
         ["99%", "1%", "50%", "0%"], 0),
        ("pr-youden", "threshold", "Assessment: optimal AE threshold is described as using:",
         ["TPR minus FPR", "Always 0.5", "num_rounds", "n_gpus"], 0),
        ("pr-xgb-zero", "zero-day", "A brand-new attack family with no training labels: which lab motivation applies?",
         ["Need unsupervised methods (Lab 2 intro)", "Increase max_depth", "Set objective to count:poisson", "Trust accuracy 100%"], 0),
        ("pr-gan-mean", "discriminator", "Lab 3 hopes mean D-score is ___ for normals vs anomalies:",
         ["close to 1 vs close to 0", "both 0.5 always", "MSE 0.004 vs 0.05 only", "num_class vs 2"], 0),
        ("pr-slide-rows", "kdd99", "Lab 1 slide table lists 'No. of Rows' as:",
         ["18 Million", "41", "7", "512"], 0),
    ]
    for qid, cid, stem, opts, ans in predict_items:
        add(
            id=qid,
            kind="application",
            bloom=3,
            concept_id=cid,
            stem=stem,
            options=opts,
            answer=ans,
            explanation="Prediction items; check the cited course source rather than the twin.",
            why_wrong={str(i): "Not the course figure or lab hope." for i in range(len(opts)) if i != ans},
            source=_src(next(x for x in all_concepts() if x["id"] == cid)),
        )

    assess = [
        ("as-obj", "Set XGB for assessment multi-class GPU training. Which pair belongs together?",
         ["objective multi:softmax and tree_method gpu_hist", "binary:logistic and Defence-GAN", "rank:pairwise and KEDA", "reg:gamma and Grove"],
         0, "multiclass"),
        ("as-enc", "Encoder design in assessment: recommended hidden stack?",
         ["At least 3–4 layers tapering to a bottleneck, consider dropout", "Single softmax over 1000 ImageNet classes", "Only XGBoost max_depth", "No input dimension needed"],
         0, "autoencoder"),
        ("as-dec", "Decoder should grow back to:",
         ["Output size equal to the input layer", "num_class", "Always 4", "One-hot protocol only"],
         0, "autoencoder"),
        ("as-dup", "NSL-KDD removed duplicates primarily to:",
         ["Prevent classifiers overfitting a particular class", "Enable gpu_hist", "Create images for pix2pixHD", "Train Defence-GAN"],
         0, "nsl-kdd"),
        ("as-cm", "Task 4 asks you to implement:",
         ["A confusion matrix for the XGB predictions", "Omniverse USD", "HPA YAML", "Perplexity search"],
         0, "confusion-matrix"),
        ("as-recon", "Task 9 reconstruction scores should use:",
         ["MSE between x_test and reconstructions", "binary:logistic margin", "WGAN critic clip", "Dask graph"],
         0, "reconstruction-error"),
        ("as-fixme", "FIXME cells in Assessment.ipynb are:",
         ["Intentional blanks you must reason through — not auto-filled answers", "Broken files", "RAPIDS bugs", "Proof of ACTUAL_RUN"],
         0, "assessment-gates"),
        ("as-shuffle", "When fitting the AE, assessment asks you to think about:",
         ["Whether to shuffle during training", "Deleting the test set", "Setting n_gpus on Keras Dense", "Exporting to NIM"],
         0, "autoencoder"),
    ]
    for qid, stem, opts, ans, cid in assess:
        add(
            id=qid,
            kind="assessment",
            bloom=6,
            concept_id=cid,
            stem=stem,
            options=opts,
            answer=ans,
            explanation="Drawn from Assessment.ipynb task statements.",
            why_wrong={str(i): "Not an assessment requirement." for i in range(len(opts)) if i != ans},
            source={"source_type": "notebook", "file": "Assessment.ipynb", "cell_index": 5},
        )

    # Sequence / fill-in style stored as MCQ for the engine
    add(
        id="seq-ad-flow",
        kind="architecture",
        bloom=5,
        concept_id="reconstruction-error",
        stem="Lab 2 detection recipe order is:",
        options=[
            "Reconstruct test → MSE scores → set threshold → labels",
            "xgb.train → nvidia-smi → pickle y_test",
            "G noise → pix2pixHD → PLC",
            "KEDA → HPA → replica",
        ],
        answer=0,
        explanation="Lab 2 Section 3 numbered steps.",
        why_wrong={"1": "That's Lab 1 tooling.", "2": "Not this lab.", "3": "Wrong course."},
        source={"source_type": "notebook", "file": "Lab2-Network Anomaly Detection using Autoencoders.ipynb", "cell_index": 40},
    )

    templates = [
        ("If a stakeholder only cares about {name}, which evidence class should a twin never wear?",
         ["ACTUAL_RUN", "SIMULATED_RESULT", "COURSE_SOURCE", "TUTOR_INTERPRETATION"], 1),
        ("Which course artifact is the first place to verify a claim about {name}?",
         ["The locator on the concept (notebook cell or slide)", "A random blog", "KEDA docs", "Dynamo Planner README"], 0),
        ("A peer confuses {name} with LLM prefill/decode. Your correction:",
         ["This DLI course is tabular network AD, not token serving", "They are identical", "Use Envoy", "Enable HPA"], 0),
        ("Design a 10-minute drill on {name}. Best active-learning order:",
         ["Predict then run the matching twin then explain back", "Read PDF chatbot answers only", "Execute kubectl from the notebook", "Skip evidence badges"], 0),
    ]
    for c in all_concepts():
        src = _src(c)
        for i, (stem_t, opts, ans) in enumerate(templates):
            add(
                id=f"x{i}-{c['id']}",
                kind=["application", "troubleshoot", "compare", "architecture"][i],
                bloom=3 + i,
                concept_id=c["id"],
                stem=stem_t.format(name=c["name"]),
                options=opts,
                answer=ans,
                explanation=c["summary"],
                why_wrong={str(j): "Off-course or unsafe." for j in range(len(opts)) if j != ans},
                source=src,
            )

    # Deduplicate by stem
    seen = set()
    unique = []
    for q in qs:
        key = q["stem"]
        if key in seen:
            continue
        seen.add(key)
        q.setdefault("validated", True)
        unique.append(q)
    return unique
