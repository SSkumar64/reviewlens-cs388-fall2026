# ReviewLens

CS388 Fall 2026 · Shiva and Ashok · Behavioral Evaluation and Robustness

ReviewLens asks two questions. Do detectors for generated reviews still work on product categories they weren't trained on? And can filtering bring a distorted rating back without throwing out original customer criticism?

The project has reproducible data preparation, four classifiers, a pinned and frozen MiniLM cache, 44 model/fold runs, evaluation, 7,000 simulated review groups, figures from the real runs, and a local demo that takes a CSV or pasted text. 78 checks cover the application, research and delivery tooling, and the standalone code distribution passes its 63 shipped tests.

The [current supplied report](output/pdf/ReviewLens_Report.pdf), error analysis, nine-slide presentation and a timed script for one presenter are ready. The clean code archive uses [standalone setup/reproduction instructions](docs/PACKAGE_README.md) and leaves out internal workflow and history files. The latest supplied PDF is packaged unchanged, with its actual pages and unverified source build recorded separately. The user chose Google Vids as the final video host and confirmed a five-minute duration and playback, so this delivery needs no separate YouTube upload. The team read-through and Canvas submission still have to happen outside the repository.

Start with [the report and submission guide](docs/SUBMISSION.md), [the recording script](docs/VIDEO_SCRIPT.md), [error analysis](docs/ERROR_ANALYSIS.md), [measured results](docs/MEASURED_RESULTS.md), [Ashok's implementation handoff](docs/ASHOK_HANDOFF.md) and [task assignments](docs/TASKS.md).

## Start the local demo

After training or on the existing prepared workspace:

```powershell
.venv\Scripts\python.exe -m streamlit run src/reviewlens/demo.py --server.address 127.0.0.1 --server.port 8501
```

Open http://127.0.0.1:8501 . The app runs on your machine. There is no publicly hosted prediction service.

Upload a UTF-8 CSV with text (or text_/review), and optional rating/category/group_id; or paste reviews and optional ratings. You can pick a model, use the validation-derived threshold or your own, or keep everything. The app shows original and filtered averages, grouping and weighted-term evidence, and exports a scored CSV. If no reviews are retained, the rating is undefined.

## Actual results

| Model | Ordinary test CG F1 | Mean CG F1 on unseen categories |
|---|---:|---:|
| TF-IDF + logistic regression | 0.9429 | 0.9095 |
| Frozen MiniLM + logistic regression | 0.8074 | 0.7660 |

The full comparison also has majority and length/rating baselines. MiniLM minus TF-IDF fixed-category F1 difference is -0.1434, with a 95% paired family-bootstrap interval [-0.1483,-0.1386]. Filtering reduces the simulated manipulation error. The zero-injection controls also show that removing original reviews shifts the rating a little. See [measured tables and limitations](docs/MEASURED_RESULTS.md).

![Measured model comparison](reports/figures/model_comparison.png)

## Dataset and label meaning

The [authors' benchmark](https://github.com/joolsa/FakeReviews) has 40,432 reviews across ten product categories, with original (OR) and GPT-2-generated (CG) source labels and ratings from 1 to 5 stars. Preparation removes 27 normalized duplicate rows, leaving 40,405, and groups near-identical text to protect split boundaries.

OR/CG labels do not independently verify honesty. The data has no product IDs, so the rating experiments use simulated category-matched groups and OR reference means. Those are not verified product-quality ratings. Restaurants, doctors, hospitals and newer generators would need their own validation.

See the [data card](docs/DATA_CARD.md), [protocol](docs/EXPERIMENT_PROTOCOL.md), and [execution freeze](docs/PROTOCOL_FREEZE.md).

## Reproduce

The pinned environment was verified on Windows/Python 3.14.4. Clone the merged main branch:

```powershell
git clone --branch main https://github.com/SSkumar64/reviewlens-cs388-fall2026.git
cd reviewlens-cs388-fall2026
python -m venv .venv
.venv\Scripts\python.exe -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install -r requirements-models.txt
.venv\Scripts\python.exe -m pip install --no-deps --editable .
.venv\Scripts\python.exe scripts/download_dataset.py
.venv\Scripts\python.exe -m reviewlens.prepare
.venv\Scripts\python.exe -m reviewlens.simulate --prepare-batches
.venv\Scripts\python.exe -m reviewlens.embeddings
.venv\Scripts\python.exe -m reviewlens.train --experiment all --model all --all-folds --run-id reproduction_cpu_v3
```

Complete evaluation/simulation/results commands, a fast TF-IDF-only path, cache behavior, and artifact contracts are in [ASHOK_HANDOFF.md](docs/ASHOK_HANDOFF.md). Recipe version 3 fingerprints the training, model, embedding, metrics, prediction and I/O code; JSON content hashes remain independent of formatting and line endings. New JSON receipts use LF on every platform. Historical receipts for reviewlens_v1_1_cpu remain unchanged. Use a new run ID for the updated code/recipe; existing saved models remain usable by the demo. Trained artifacts and downloaded data stay local.

If an existing virtual environment lacks pip, restore its bundled installer with .venv\Scripts\python.exe -m ensurepip --upgrade, then use the install commands above. The project's research dependencies stay the same.

Result regeneration reuses an existing matching coding CSV without rewriting annotations. If a different run selects different cases or scores, it refuses replacement; choose a new ignored destination with --case-pack outputs/analysis/NEW_RUN/human_error_coding.csv. Keep completed coding files and their human authorship separate from generated drafts.

For analysis of existing frozen predictions, `.venv\Scripts\python.exe -m reviewlens.results --run-id reviewlens_v1_1_cpu --output-dir tmp/NEW_ANALYSIS` writes result JSON, figures and measured notes into an isolated directory. The source prediction run keeps its original ID. Comparison caches bind code and protocol hashes as well as prediction/data hashes; changed analysis code cannot reuse the old interval. Simulation errors are conditional on defined filtered ratings, with defined/total batch counts and all-filtered share shown beside the error. Protocol settings determine the exclusion limit, simulation sizes and bootstrap settings.

## Exploratory error coding

The fixed 40-case sample now has a full-codebook AI-assisted analysis, disclosed in the report and [analysis notes](docs/ERROR_ANALYSIS.md). `reports/ai_assisted_coding.json` contains verified v2 aggregate counts and provenance. The original v1 receipt and runner are preserved. No independent human coding or human agreement is claimed: the supplied 20-case file has unconfirmed authorship and independence.

Run `scripts/label_ai_reviews_v2.py` only with the private original pack, matching manifest, installed local Ollama model and cached tokenizer. Then `scripts/export_ai_coding_summary.py --version 2 --latex` checks input/runner/CSV hashes, frozen IDs, counts and mechanical rules before updating the public aggregate and report fragment. Private review text, per-case labels, evidence and workbooks stay under ignored `outputs/`. The original pack and blank coding sheets are preserved. The original genuine two-human workflow remains available for future confirmed independent annotations and rejects AI status.

The recording deck is [available as PowerPoint](docs/presentation/ReviewLens_Recording_Deck.pptx), with [timed narration](docs/VIDEO_SCRIPT.md). [Scoring](docs/screenshots/score-reviews.jpg), [rating impact](docs/screenshots/rating-impact.jpg) and [results](docs/screenshots/results.jpg) screenshots show the local app using synthetic inputs.

## Tests

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.venv\Scripts\python.exe -m pip install --no-deps --editable .
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Synthetic tests require no review dataset or model download. The GitHub workflow runs the same suite. Tests cover family-safe splits, hand-worked metrics, validation-only thresholds, complete prediction populations, artifact tampering, probability orientation, cache checks, saved models, and CSV/application behavior.

## Microsoft MarkItDown

[Microsoft MarkItDown](https://github.com/microsoft/markitdown) extracts text from supporting documents. Install its full optional dependency set separately with requirements-tools.txt. Ten local format smoke checks passed. Service-backed capabilities need their own configuration. Review CSVs stay structured for training.

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-tools.txt
.venv\Scripts\python.exe scripts/convert_materials.py "CS388_Final_Project_Fall2026 (1).pdf" --output docs/source/course_handout.md
```

See [the full capability matrix](docs/MARKITDOWN.md). Source PDFs, extracted handouts, review texts, caches, trained models, and row-level results are excluded from Git.

## Team documents and deliverables

- [Project plan](docs/PROJECT_PLAN.md), [technical interfaces](docs/TECHNICAL_APPROACH.md), [collaboration](CONTRIBUTING.md).
- [Shiva handoff](docs/SHIVA_HANDOFF.md), [Ashok handoff](docs/ASHOK_HANDOFF.md), [task board](docs/TASKS.md).
- [Timeline](docs/TIMELINE.md), [report/video outline](docs/REPORT_AND_VIDEO.md), [sources](docs/SOURCES.md).
- [Course requirements](docs/COURSE_REQUIREMENTS.md): December 4, 2026, 11:59 p.m. Central; one Canvas ZIP with code and a 6 to 8 page NeurIPS 2026 PDF excluding references. Include an unlisted 5 to 6 minute video link near the PDF top. Exclude datasets and video files.
