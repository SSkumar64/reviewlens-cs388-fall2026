# ReviewLens code

ReviewLens tests classifiers that separate original product reviews from generated ones. It measures how well they carry over to unseen product categories and what filtering does to average ratings. Source labels do not establish fraud or honesty. The rating experiments use simulated category-matched groups, not real product histories.

Unzip the archive and open the `code` folder. Inside are the application and source code, research tests, configuration, data acquisition and analysis scripts, aggregate results and figures, and four invented demo reviews. We left out datasets, trained models, cached embeddings, private predictions and private annotation text.

## Setup and tests

The pinned environment was exercised on Windows with Python 3.14.4. These commands use PowerShell; on other systems use the corresponding virtual-environment Python path.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-test.txt
.venv\Scripts\python.exe -m pip install --no-deps --editable .
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The tests use synthetic fixtures and do not need the review dataset or downloaded model weights.

## Reproduce the experiments

The full CPU run also needs the pinned modeling dependencies. Install PyTorch using the command for the tested Windows/Linux CPU setup, then run:

```powershell
.venv\Scripts\python.exe -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
.venv\Scripts\python.exe -m pip install -r requirements-models.txt
.venv\Scripts\python.exe scripts/download_dataset.py
.venv\Scripts\python.exe -m reviewlens.prepare
.venv\Scripts\python.exe -m reviewlens.simulate --prepare-batches
.venv\Scripts\python.exe -m reviewlens.embeddings
.venv\Scripts\python.exe -m reviewlens.train --experiment all --model all --all-folds --run-id reproduction_cpu_v3
.venv\Scripts\python.exe -m reviewlens.evaluate --predictions outputs/experiments/reproduction_cpu_v3/predictions --compare tfidf_logreg minilm_logreg --output reports/evaluation_results.json
.venv\Scripts\python.exe -m reviewlens.simulate --predictions outputs/experiments/reproduction_cpu_v3/predictions --summary reports/simulation_results.json
.venv\Scripts\python.exe -m reviewlens.results --run-id reproduction_cpu_v3 --case-pack outputs/analysis/reproduction_cpu_v3/human_error_coding.csv
```

Use a new run ID after changing the code or configuration. The included aggregate results describe the original `reviewlens_v1_1_cpu` run; newly generated artifacts have their own run identifiers. The configuration records the exact MiniLM model revision, tokenizer limit, seeds, selection grids and simulation settings. File and content hashes let you check reproducibility and integrity.

For a quick run of the text model without downloading MiniLM, after dataset download/preparation, run `reviewlens.train --experiment iid --model tfidf_logreg --run-id quickstart_v2` with the same Python executable.

## Demo

After the full reproduction, open the three-tab application with:

```powershell
.venv\Scripts\python.exe -m streamlit run src/reviewlens/demo.py
```

The built-in sample loads 100 original and 100 generated reviews from the reproduced test split. `examples/demo_reviews.csv` contains invented inputs. Scores estimate benchmark source, not verified deception. The app compares the original and estimated filtered averages, and handles missing ratings and cases where no reviews are retained.

## Analysis and optional conversion

Dataset details are in [DATA_CARD.md](docs/DATA_CARD.md), the evaluation design in [EXPERIMENT_PROTOCOL.md](docs/EXPERIMENT_PROTOCOL.md), and observed results in [MEASURED_RESULTS.md](docs/MEASURED_RESULTS.md). The [error analysis](docs/ERROR_ANALYSIS.md) and `reports/ai_assisted_coding.json` describe exploratory AI-assisted labels; these are not independent human annotations. Row-level labels and review text are private, so you can only rerun the annotation exactly with the original private inputs. The scripts still contain the annotation method and the aggregate-export checks.

`scripts/convert_materials.py` supports optional document conversion through Microsoft MarkItDown; install `requirements-tools.txt` as needed. The research pipeline does not depend on it. Cloud, OCR, speech and other external conversion services need their own tools or configured services.

The report PDF is supplied separately from this code distribution. Document-authoring tools and report source are not included here. Attribution is in `THIRD_PARTY_NOTICES.md`. The dependency links and exact model revisions tell you what you need to reproduce the work.
