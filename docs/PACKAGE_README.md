# ReviewLens code

ReviewLens evaluates original-versus-generated product-review classifiers, transfer to unseen product categories, and the effect of filtering on average ratings. Source labels do not establish fraud or honesty. The rating experiments use simulated category-matched groups, not real product histories.

Unzip the archive and open the `code` folder. The distribution contains application/source code, research tests, configuration, acquisition/analysis scripts, aggregate results and figures, and four invented demo reviews. Datasets, trained models, cached embeddings, private predictions, and private annotation text are not included.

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

The complete CPU run additionally uses the pinned modeling dependencies. Install PyTorch using the command for the tested Windows/Linux CPU setup, then run:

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

Use a new run ID after changing the code or configuration. The included aggregate results describe the original `reviewlens_v1_1_cpu` run; newly generated artifacts have their own run identifiers. The configuration retains the exact MiniLM model revision, tokenizer limit, seeds, selection grids and simulation settings. File/content hashes support reproducibility and integrity.

A quick text-model run avoids MiniLM downloads: after dataset download/preparation, run `reviewlens.train --experiment iid --model tfidf_logreg --run-id quickstart_v2` with the same Python executable.

## Demo

After the full reproduction, open the three-tab application with:

```powershell
.venv\Scripts\python.exe -m streamlit run src/reviewlens/demo.py
```

The local sample loads 100 original and 100 generated reviews from the reproduced test split. `examples/demo_reviews.csv` contains invented inputs. Scores estimate benchmark source, not verified deception. The application compares original and estimated filtered averages and handles missing ratings and empty retained groups.

## Analysis and optional conversion

Dataset details are in [DATA_CARD.md](docs/DATA_CARD.md), the evaluation design in [EXPERIMENT_PROTOCOL.md](docs/EXPERIMENT_PROTOCOL.md), and observed results in [MEASURED_RESULTS.md](docs/MEASURED_RESULTS.md). The [error analysis](docs/ERROR_ANALYSIS.md) and `reports/ai_assisted_coding.json` describe exploratory AI-assisted labels; these are not independent human annotations. Row-level labels/review text remain private, so the exact annotation rerun requires its original private inputs. The supplied scripts retain the annotation method and aggregate-export checks.

`scripts/convert_materials.py` supports optional document conversion through Microsoft MarkItDown; install `requirements-tools.txt` as needed. This is separate from the research pipeline. Cloud, OCR, speech and other external conversion services require their own available tools or configured services.

The report PDF is supplied separately from this code distribution. Document-authoring tools and report source are not included here. Attribution is in `THIRD_PARTY_NOTICES.md`. Dependency links and exact model revisions identify the materials needed for reproduction.
