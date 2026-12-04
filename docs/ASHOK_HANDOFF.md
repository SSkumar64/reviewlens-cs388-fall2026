# Ashok implementation handoff

Completed implementation checkpoint: November 27, 2026. Branch: ashok/models-demo (includes Shiva's implementation). The user authorized both roles. The implementation and technical review were automated, and neither teammate has personally signed off because of them.

## Completed core work

| Task | Evidence |
|---|---|
| B01 | CPU PyTorch and pinned model/demo dependencies installed; common model interface and explicit CG probability orientation tested. |
| B02 | Majority, length/rating logistic regression, and word TF-IDF logistic regression implemented; C selected on source validation. |
| B03 | Frozen pinned MiniLM encoder/cache plus logistic regression implemented. 40,405 x 384 vectors; cache hashes, normalization, resume, truncation, and encoding time recorded. |
| B04 | All four models completed the ordinary split and ten leave-one-category-out folds: 44 model/fold artifacts and 128 complete prediction groups. Real evaluation and 7,000 simulated groups completed. |
| B05 | Working local Streamlit CSV/paste demo with model selection, threshold/retain-all controls, original/filtered averages, category notices, grouping, weighted-term evidence, and CSV export. |

Additional completed features: linear model evidence (X01), batch/group displays and exports (X09), measured figures, and an unannotated human error-coding pack. General new-industry deployment, newer generators, and calibration remain extensions.

## Start the existing local demo

```powershell
.venv\Scripts\python.exe -m streamlit run src/reviewlens/demo.py --server.address 127.0.0.1 --server.port 8501
```

Local URL: http://127.0.0.1:8501 . It runs only on your computer. The public repository shares the source code and hosts no prediction service.

The default is the fast TF-IDF text model. Models load from models/RUN/iid/*.joblib. These are trusted project artifacts, and the app does not accept uploaded model files. A CSV needs text (or text_/review); rating, category, group_id are optional. The metadata baseline requires ratings. The input limit is 5,000 valid reviews per batch.

## Reproduce the full run from the public branch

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
.venv\Scripts\python.exe -m reviewlens.evaluate --predictions outputs/experiments/reproduction_cpu_v3/predictions --compare tfidf_logreg minilm_logreg --output reports/evaluation_results.json
.venv\Scripts\python.exe -m reviewlens.simulate --predictions outputs/experiments/reproduction_cpu_v3/predictions --summary reports/simulation_results.json
.venv\Scripts\python.exe -m reviewlens.results --run-id reproduction_cpu_v3 --case-pack outputs/analysis/reproduction_cpu_v3/human_error_coding.csv
.venv\Scripts\python.exe -m streamlit run src/reviewlens/demo.py
```

Use a new run ID for a changed code/configuration recipe. Recipe version 3 fingerprints models, embeddings, train, metrics, predictions and I/O code, canonically hashes JSON values, and writes new JSON receipts with LF. Historical version-1/2 receipts are preserved and are not relabeled as new runs. Completed identical version-3 model/fold outputs are checksum-verified and reused. Existing matching coding packs retain their original bytes and annotation columns; a differing pack requires a new --case-pack path. The published aggregate receipts describe reviewlens_v1_1_cpu; reproduction outputs have their own run ID/receipts. The pinned environment was verified on Windows/Python 3.14.4. The CPU PyTorch command is intended for Windows/Linux; other platforms may require the platform-specific official PyTorch install.

To validate analysis changes against frozen predictions without replacing published reports, add `--output-dir tmp/NEW_ANALYSIS` to `reviewlens.results`. Its comparison cache now fingerprints the code and protocol in addition to predictions/data. Paired macro bootstrap uses the same defined categories for both models. E3 reports conditional error together with defined/total batch counts and all-filtered share; report limits, injection sizes and bootstrap settings come from the protocol. The source prediction run ID stays unchanged during analysis.

The fast TF-IDF-only path needs requirements-test.txt and the local package, plus download/prepare/train --experiment iid --model tfidf_logreg --run-id quickstart_v2. It does not require MiniLM weights.

## Measured outcomes

Read [MEASURED_RESULTS.md](MEASURED_RESULTS.md) for actual tables and limitations.

- TF-IDF CG-class F1: 0.9429 on the ordinary test split; 0.9095 mean across unseen categories.
- MiniLM CG-class F1: 0.8074 ordinary; 0.7660 mean across unseen categories.
- MiniLM minus TF-IDF fixed-category F1 difference: -0.1434; 95% paired family-bootstrap interval [-0.1483,-0.1386].
- Simulated filtering reduced rating distortion, but zero-injection controls show a small shift from removing original reviews.
- The source-validation 5% OR-exclusion constraint did not hold in every target category; those breaches are retained in the results.

These findings hold for this original/GPT-2 benchmark and the simulated category groups. They don't show that we can detect fraud in general or recover a product's true rating.

## Evidence and local artifacts

Public: configs/models.json, docs/PROTOCOL_FREEZE.md, reports/encoder_provenance.json, reports/embedding_cache.json, reports/runs/reviewlens_v1_1_cpu/, reports/evaluation_results.json, reports/simulation_results.json, reports/results_summary.json, reports/macro_category_comparison.json, reports/figures/.

Local/ignored: raw reviews, processed rows/manifests, embedding matrix and downloaded weights, trained joblib files, row-level predictions, simulation outputs, and outputs/analysis/human_error_coding.csv. Model artifacts are not included in the public repository; reproduce training to create them on another machine.

## Tests and remaining project work

Run python -m unittest discover -s tests -v. The checks use synthetic fixtures; they need no review dataset or model download. They cover saved model parity, probability orientation, training-only vocabularies, cache checks, validation selection, CSV upload, missing ratings, grouping, empty retained results, annotation preservation, canonical recipe resume, run-ID validation, shared-category bootstrap, protocol-derived reports, and submission boundaries. GitHub's synthetic test workflow uses the lightweight requirements-test.txt.

J01 human coding remains uncompleted: the private pack has 80 error cases and 20 successes, with blank independent-code columns. J02 to J05 report, recording, and final Canvas submission remain separate deliverables. Automated outputs are no basis for claiming manual agreement or independently verified honesty.

## Timing interpretation

Per-candidate fit_seconds includes fitting plus validation scoring/metric computation. Fold totals include preprocessing, all registered candidates, held-out scoring, and artifact writing. Cached MiniLM prediction timings exclude separately recorded frozen encoding, so they must not be presented as end-to-end transformer latency. RSS values are sampled observations rather than continuous peak-memory measurements.
