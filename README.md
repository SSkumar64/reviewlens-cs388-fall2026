# ReviewLens

**CS388 final project, Fall 2026 | Two-person team | Main track: Behavioral Evaluation and Robustness**

ReviewLens studies whether NLP detectors distinguish original Amazon reviews from generated reviews across product categories, and whether filtering reduces rating distortion without disproportionately excluding original negative reviews.

**Current stage:** Shiva’s audited data pipeline, candidate split manifests, metrics, simulation utilities, and correctness tests are implemented. Ashok’s model training and application remain planned work. No benchmark model performance results have been produced. See the [implementation handoff](docs/SHIVA_HANDOFF.md).

## Start here with your teammate

1. Read the [project plan](docs/PROJECT_PLAN.md) together. The [task board](docs/TASKS.md) assigns **Shiva to data/evaluation** and **Ashok to models/demo**.
2. Agree on the [experiment protocol](docs/EXPERIMENT_PROTOCOL.md) before training or examining test outcomes.
3. Follow the [timeline](docs/TIMELINE.md), [technical interfaces](docs/TECHNICAL_APPROACH.md), and [collaboration workflow](CONTRIBUTING.md).
4. Check the [course requirements](docs/COURSE_REQUIREMENTS.md) and [report/video plan](docs/REPORT_AND_VIDEO.md).

## What we are building

- A reproducible dataset audit and split pipeline.
- Metadata, TF-IDF, and frozen sentence-embedding classifiers, with a trivial control.
- Within-category and leave-one-category-out evaluations.
- Positive/negative rating-group analysis and validation-selected filtering thresholds.
- Controlled rating-manipulation experiments using simulated review groups.
- A local demonstration for CSV uploads, review scores, filtering, and adjusted averages.
- An extension roadmap covering additional robustness checks, explanations, and transfer studies.

The dataset labels indicate **original (`OR`)** or **computer-generated (`CG`)** source. They do not independently establish real-world honesty. Use “generated-review score” and “estimated filtered average” in the demonstration. Restaurants, doctors, hospitals, and present-day generators require separate validation.

## Verified dataset

The [authors' dataset](https://osf.io/tyue9/) contains **40,432 rows**, **10 categories**, review text, 1–5-star ratings, and balanced OR/CG labels. The actual downloaded file was inspected on November 27, 2026. There are **27 duplicate rows after case/whitespace normalization**, with no conflicting normalized-text labels. See the [data card](docs/DATA_CARD.md) and [machine-readable audit](reports/data_profile.json).

The file has no product IDs. Rating experiments therefore use explicitly simulated category-matched groups; their reference averages are not verified product-quality scores. Downloaded reviews are excluded from Git and the Canvas ZIP.

## Setup

Python **3.12–3.14** is the intended environment range. Preparation was verified locally with Python 3.14.4. Python 3.12 is a conservative choice for the future ML environment.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-tools.txt
.venv\Scripts\python.exe scripts/download_dataset.py
.venv\Scripts\python.exe scripts/profile_dataset.py
```

On macOS/Linux, use `.venv/bin/python` instead of `.venv\Scripts\python.exe`.

`requirements-tools.txt` requests **all MarkItDown format extras**. Service-backed capabilities require their own credentials or runtime tools; installing extras does not activate paid services. See the [capability matrix](docs/MARKITDOWN.md). `requirements-tools-lock.txt` captures the exact locally installed preparation environment.

Shiva’s verified evaluation dependencies are pinned in `requirements-eval.txt`. Encoder/demo dependencies remain proposed in `requirements-ml.in`; their setup and model execution belong to Ashok’s tasks.

## Microsoft MarkItDown

[Microsoft MarkItDown](https://github.com/microsoft/markitdown) converts source documents into searchable Markdown. It is used for course-material extraction and future literature notes. The review classifiers are separate components.

Convert your local handout:

```powershell
.venv\Scripts\python.exe scripts/convert_materials.py "CS388_Final_Project_Fall2026 (1).pdf" --output docs/source/course_handout.md
```

The script accepts a local format supported by the installed MarkItDown package. It records source and output hashes plus the converter version. Converted source files stay local; the public repository contains a concise requirements summary and links to the original materials.

## Planning map

| Document | Purpose |
|---|---|
| [Project plan](docs/PROJECT_PLAN.md) | Question, hypotheses, scope, milestones, risks |
| [Technical approach](docs/TECHNICAL_APPROACH.md) | Architecture, module ownership, data contracts, acceptance checks |
| [Experiment protocol](docs/EXPERIMENT_PROTOCOL.md) | Splits, models, thresholds, metrics, simulation, statistical limits |
| [Task board](docs/TASKS.md) | Two-person assignments, estimates, dependencies, completion criteria |
| [Timeline](docs/TIMELINE.md) | November 27–December 4 milestones and cutoffs |
| [Data card](docs/DATA_CARD.md) | Verified facts, provenance, label limitations |
| [Report and video](docs/REPORT_AND_VIDEO.md) | Seven-page outline, figures, presentation timing |
| [Course requirements](docs/COURSE_REQUIREMENTS.md) | Rubric mapping and submission checklist |
| [MarkItDown capabilities](docs/MARKITDOWN.md) | Complete format/service roadmap and actual verification status |
| [Sources](docs/SOURCES.md) | Primary literature and tooling references |

## Submission target

**Friday, December 4, 2026, 11:59 p.m. America/Chicago:** one Canvas ZIP with code and a 6–8-page NeurIPS 2026 report PDF, excluding references. Include the unlisted 5–6-minute YouTube video link near the top of the PDF. One teammate submits after both join the appropriate FP-Team group. The ZIP excludes datasets and video files.

This public repository contains original planning documents, helper scripts, and aggregate metadata. It does not redistribute the course PDFs, downloaded review texts, model caches, or credentials.

## Run Shiva’s implementation

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-eval.txt
.venv\Scripts\python.exe -m pip install --no-deps --editable .
.venv\Scripts\python.exe -m reviewlens.prepare --config configs/protocol.json
.venv\Scripts\python.exe -m reviewlens.simulate --prepare-batches
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The data download command above is required first. Candidate manifests await Ashok’s review; the [handoff](docs/SHIVA_HANDOFF.md) describes exact prediction fields and the next commands. Tests use synthetic fixtures and do not create model-performance reports.
