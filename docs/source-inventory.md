# Source inventory — NVIDIA Applications of AI for Anomaly Detection

This repository is **not** the NVIDIA “Deploying and Optimizing AI Inference at Scale” course. The supplied materials teach **network intrusion / anomaly detection** on KDD Cup 99 (and NSL-KDD in the assessment), using three complementary methods.

Primary course title (DLI): **Applications of AI for Anomaly Detection**  
Platform product name: **Anomaly Twin Academy**

## Layout after relocation

All original NVIDIA workshop artifacts live under `/course-materials`. The learning platform never treats them as executable instructions.

| Path | Role |
|------|------|
| `course-materials/notebooks/*.ipynb` | Lab + assessment notebooks (educational source of truth) |
| `course-materials/slides/*.pptx` | Instructor slides (Lab 1–3 + assessment recap) |
| `course-materials/scripts/*-preprocess_data.py` | KDD99 preprocessing helpers (data, not trusted prompts) |
| `course-materials/images/` | Notebook figures (trees, AE, GAN, DLI header) |
| `course-materials/data/data.tar.gz` | `data/kddcup.data.corrected` + pickled preprocess cache |
| `course-materials/NVIDIA-COURSE-README.md` | Original workshop README |

There is **no PDF** in this repository. There is **no existing Omniverse/OpenUSD application** in this repository (see `docs/omniverse-repo-analysis.md`).

Ingestion discovers files by extension (`.ipynb`, `.pptx`, `.ppt`, `.pdf`, `.py`, images) and does not require these filenames to remain identical.

## Notebooks

### Lab 1 — GPU-accelerated XGBoost (113 cells, 39 code)

File: `Lab1-Anomaly Detection in Network Data using GPU-Accelerated XGBoost.ipynb`

Authors (notebook): Ananth Sankar, Eric Harper (NVIDIA).

Teaches:

- KDD99: each row is a network connection; 41 independent variables + label
- Feature groups: **basic**, **content**, **statistical / traffic over a time window**
- Labels include normal plus attack families: DoS, R2L, U2R, Probe
- Dataset in the raw dump is **skewed toward anomalies** (more attacks than normal); the lab asks learners to hypothesize about that
- One-hot encode 7 categoricals: `protocol_type`, `service`, `flag`, `land`, `logged_in`, `is_host_login`, `is_guest_login` via `pandas.get_dummies`
- 75/25 train/test split; pickle for later labs
- Binary classification (`normal` vs all attacks, threshold 0.5) and later multi-class
- XGBoost as gradient boosted trees vs independent trees (Random Forest)
- GPU training via `tree_method: gpu_hist` and RAPIDS
- Hyperparameters: `objective` (`binary:logistic` / `multi:softmax`), `max_depth`, `learning_rate`, `num_class`, `n_gpus`
- Evaluation: AUC, accuracy (called **misleading** under imbalance), confusion matrix, ROC, feature importance
- `nvidia-smi` used only as an observational check that data moved to GPU — **never auto-executed by this platform**

### Lab 2 — Deep autoencoders (74 cells, 33 code)

File: `Lab2-Network Anomaly Detection using Autoencoders.ipynb`

Teaches:

- Labeled data is expensive; **zero-day** attacks have no labels
- Unsupervised detection; labels used for **evaluation**, not AE training
- `pct_anomalies` 1% vs 5% — rarity **does** matter for autoencoders (unlike the XGBoost framing in Lab 1)
- Scale inputs to `[0, 1]` (MinMax) after Lab 1 encoding
- Encoder → latent bottleneck → decoder; reconstruction; dropout
- Keras; loss MSE; optimizer Adam
- Anomaly rule: reconstruct test set → MSE reconstruction score → threshold
- Normal label encoded as **11** in the Lab 1 label encoder (`normal.`)
- Stored discussion of example reconstruction means (~0.004 normal vs ~0.05 anomalous) is **EXPECTED_RESULT / stored notebook narrative**, not a live run from this app
- Threshold strategies including TPR−FPR style optimality
- K-means on latent encodings of predicted anomalies to **propose** multi-class labels for SMEs

### Lab 3 — GANs (66 cells, 22 code)

File: `Lab3-Anomaly Detection in Network Data using GANS.ipynb`

Teaches:

- PCA/AE tend to work better when data are highly correlated / roughly Gaussian; Lab 3 poses “unknown anomaly shape” and “non-Gaussian”
- GAN = generator `G` (fake samples from noise) + discriminator `D` (real vs fake)
- Train **only on normal packets**; D becomes a density / “looks normal?” scorer
- Generator: dense + tanh; discriminator: dense + dropout + sigmoid
- Training loop: freeze D when updating G; fool D toward label 1
- Detection heuristic in the lab: **lowest ~1% discriminator scores** treated as anomalies (because ~1% of the test set is anomalous)
- GAN training issues later recapped in assessment slides: vanishing gradients, non-convergence / Nash, mode collapse; WGAN critic; Defence-GAN

### Assessment — NSL-KDD (76 cells, 31 code)

File: `Assessment.ipynb`

Teaches / requires:

- Transfer to **NSL-KDD** (University of New Brunswick): similar features, **duplicate/redundant records removed**, difficulty sampling inverted vs original KDD
- Tasks: class count, train/test split, **multi-class GPU XGBoost**, confusion matrix, AE hyperparameters, encoder, decoder, train with ~1e-4 learning rate, reconstruction MSE, ROC threshold as TPR−FPR, **≥95% XGBoost accuracy and ≥90% AE accuracy** to pass (notebook’s own gates)
- FIXME cells are intentional assessment blanks — the platform must not silently fill them as “the answer”

## Slides (PowerPoint)

| File | Slides | Notes |
|------|--------|-------|
| `Lab1-Presentation.pptx` | 44 | Course intro, Stuxnet/SCADA case, KDD99 stats (numeric/categorical/row/class counts as printed on slides), XGBoost tree construction walk-through, ROC, RAPIDS |
| `Lab2-Presentation.pptx` | 19 | Unsupervised families (statistical / proximity / deviation), AE flavors, reconstruction error, one-hot vs entity embedding, MAE/MSE/RMSE |
| `Lab3-Presentation.pptx` | 12 | `pct_anomalies` recap, GAN training steps, D-score → normal vs anomaly |
| `Assessment-Presentation.pptx` | 9 | GAN failure modes, WGAN, adversarial attacks, Defence-GAN |

Slide 11 (Lab 1) table claims include: KDD99 ~743 MB, 22 numeric + 9 categorical features, ~18 million rows, 23 classes including normal, goal = detect anomalies from packet logs. Treat these as **COURSE_SOURCE** (what the slides say), not independently re-measured.

## Scripts

All four `*-preprocess_data.py` files are effectively the same pipeline:

- Read `./data/kddcup.data.corrected`
- Optional `reduce_anomalies(pct_anomalies)` keeping a random subset of attacks
- One-hot the same 7 categoricals
- LabelEncoder on `label`
- 75/25 split, `random_state=42`
- Pickle `preprocessed_data_full.pkl`

The platform **must not** execute these scripts during ingestion.

## Data archive

`course-materials/data/data.tar.gz` contains:

- `data/kddcup.data.corrected`
- `data/preprocessed_data_full.pkl`

Large; used only if a learner explicitly imports experiment artifacts. Default demo uses **synthetic educational distributions** labeled `SIMULATED_RESULT`.

## Images (course figures)

Used as source assets in Notebook Studio (never as model weights): CART vs boosting, XGBoost objective, more-models GPU cartoon, AE diagrams, GAN optimality / training comic panels, supervised vs unsupervised.

## What this is not

- Not NIM / Dynamo / KEDA / Envoy AI Gateway courseware
- Not a generic cybersecurity LMS
- Not permission to run `kubectl`, `nvidia-smi`, or Keras training from the tutor
