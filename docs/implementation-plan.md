# Implementation plan — Anomaly Twin Academy

## Product

A personalized technical learning platform whose **first course** is NVIDIA DLI **Applications of AI for Anomaly Detection** (XGBoost, autoencoders, GANs, NSL-KDD assessment).

Pedagogy loop: **Learn → Predict → Experiment → Observe → Explain → Diagnose → Practice → Prove Mastery**.

## Defaults (no blocking questions)

| Decision | Default |
|----------|---------|
| First-run providers | **Ask the learner which API to use** (Demo / OpenAI / NVIDIA NIM). Voice and Perplexity stay optional. |
| Course vs Research | Course Mode default; Research Mode requires Perplexity + explicit toggle |
| Database | SQLite for zero-dependency demo; PostgreSQL+pgvector via Compose |
| Omniverse | Bridge + scaffold; core app never requires Kit |
| Notebook execution | Parse only; no shell/Python/Keras/kubectl execution |
| Demo | Fully offline, deterministic twins, retrieval tutor |

## Phases (executed in this branch)

1. **Inspect** — inventory, relocate sources, Omniverse gap analysis  
2. **Foundation** — ingest PPTX/notebooks, provenance, hybrid search, concept graph  
3. **Learning engine** — diagnostic, mastery, FSRS, questions, misconceptions  
4. **Tutor** — provider abstraction, Course/Research modes, citations, teach-back, inference telemetry panel  
5. **Notebook Studio** — every notebook, cell tabs, evidence-labeled outputs  
6. **Digital twins** — ten web twins sharing `TwinStateEngine`  
7. **Experiments** — import AIPerf-like JSON/CSV/metrics; comparison workbench  
8. **Voice** — ElevenLabs / Sarvam / OpenAI Realtime adapters (optional)  
9. **Omniverse** — analysis + bridge + USD scaffold  
10. **Deploy** — Compose, Vercel notes, Modal stub, NVIDIA runtime folder  

## Digital twins (adapted to *this* course)

The inference-serving twins from a different NVIDIA course are **not** applicable. Mapping:

| Twin | Teaches |
|------|---------|
| 1 Feature pipeline | KDD99 basic/content/traffic features → one-hot → scale |
| 2 Class imbalance | Accuracy vs recall when attacks are rare or oversampled |
| 3 XGBoost GPU | Boosting rounds, `gpu_hist`, depth vs regularization |
| 4 Autoencoder | Bottleneck, reconstruction MSE, dropout train/val gap |
| 5 Threshold / ROC | Sweep threshold; TPR/FPR; why 0.5 is not sacred |
| 6 GAN training | G vs D loop, frozen D, non-convergence / mode collapse knobs |
| 7 GAN detector | D-score; lowest-p% heuristic vs true anomaly rate |
| 8 Method compare | Supervised XGB vs AE vs GAN — no universal winner |
| 9 Latent clustering | K-means on AE latent; SME labeling story |
| 10 Assessment arena | NSL-KDD constraints; defend XGB+AE design |

## Evidence

Every twin output is `SIMULATED_RESULT`. Stored notebook numbers are `EXPECTED_RESULT` unless the learner imports a file (`ACTUAL_RUN`). Tutor prose is `TUTOR_INTERPRETATION`. Web answers in Research Mode are `EXTERNAL_RESEARCH`.
