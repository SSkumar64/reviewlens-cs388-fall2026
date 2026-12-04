# Shiva implementation handoff to Ashok

Checkpoint: November 27, 2026. Branch: shiva/data-evaluation. Protocol v1.1. No model has been trained yet, so there are no benchmark results to report.

## Completed implementation and observed data facts

| Task | Evidence/status |
|---|---|
| A01 | Raw checksum validated; 40,432 rows become 40,405 after removing 27 normalized duplicate rows; original text and duplicate metadata audit preserved. |
| A02 | 105 similarity edges form 74 non-singleton families covering 165 rows. Family-aware IID and ten held-out-category manifests generated. No detected family crosses roles. Candidate manifests await Ashok's protocol review. |
| A03 | Metrics, validation-only thresholds, subgroup reports, paired family bootstrap, prediction-contract validation, checksums, and evaluation CLI implemented and tested on synthetic/hand-worked fixtures. Real-model evaluation awaits B02/B04. |
| A04 | Shared 7,000 simulation batches generated; both attack directions and zero attack; no-filter/oracle/matched-random/model filtering implemented and tested. Real-model runs await B04. |
| A05 | Actual data-preparation overview produced. Model-result figures and final E3 findings await actual predictions. |

The clean source-label balance is OR=20,215 and CG=20,190. The IID candidate split contains 28,283 training, 6,063 validation, and 6,059 test rows. Family grouping and stratum rounding explain small deviations from exact percentages.

## Reproduce on your machine

```powershell
git fetch origin
git switch --track origin/shiva/data-evaluation
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-eval.txt
.venv\Scripts\python.exe -m pip install --no-deps --editable .
.venv\Scripts\python.exe scripts/download_dataset.py
.venv\Scripts\python.exe -m reviewlens.prepare --config configs/protocol.json
.venv\Scripts\python.exe -m reviewlens.simulate --prepare-batches
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

If the branch is already local, use git switch shiva/data-evaluation instead. MarkItDown is optional for model training; the complete document-tool setup is separately documented in requirements-tools.txt and docs/MARKITDOWN.md.

Review the aggregate reports/data_preparation.json, reports/simulation_preparation.json, and reports/reproducibility_check.json. Row-level files stay local in data/processed/.

## Data and manifest interfaces

reviews.csv fields:
row_id,family_id,text,category,rating,label,y,raw_row_number,n_words

family_id and n_words extend the original planned row contract. The required original fields remain. y is 0=OR and 1=CG. Preserve row IDs and original text. Read using reviewlens.io.read_processed.

Manifests are data/processed/manifests/iid.csv and loco__CATEGORY.csv. Their fields are protocol_version,dataset_sha256,fold_id,row_id,family_id,role. Train only on train, tune only on validation. For E2, source_control_test and target_test remain held out.

The registered near-duplicate definition is word-trigram set Jaccard >=0.85 for at least ten word tokens, plus exact nonempty token sequences for shorter text. Connected components define families. Source rows belonging to a held-out target family are quarantined. None required quarantine in this particular data version. Since the audit is lexical, it cannot show that families are independent in meaning or source.

## Prediction CSV Ashok must produce

```text
protocol_version,run_id,model_id,fold_id,role,row_id,category,rating,y_true,score_cg,y_pred_05,threshold_selected,excluded_selected
```

- protocol_version is 1.1; model_id should match configs/protocol.json.
- Use one run_id for a complete experimental run across its category folds so aggregate reporting can group it.
- score_cg is the probability for class 1, selected from classifier.classes_ explicitly.
- y_pred_05 = int(score_cg >= 0.5).
- Save complete validation and test/control populations, not selected examples.
- Compute the selected threshold from validation scores using reviewlens.metrics.select_filter_threshold(..., role="validation").
- excluded_selected = int(score_cg >= threshold_selected).
- Reuse that threshold for source-control and target rows in the fold.
- Do not put text into prediction CSVs.

All score/model files remain in ignored outputs/. The evaluator checks identities, metadata, complete populations, manifest checksums, protocol version and validation-selected thresholds. If anything is inconsistent, it rejects the run and publishes no partial results.

## Run when actual predictions are ready

```powershell
.venv\Scripts\python.exe -m reviewlens.evaluate --predictions outputs/predictions --output reports/evaluation_results.json
.venv\Scripts\python.exe -m reviewlens.evaluate --predictions outputs/predictions --compare tfidf_logreg minilm_logreg --output reports/evaluation_with_comparisons.json
.venv\Scripts\python.exe -m reviewlens.simulate --predictions outputs/predictions --output outputs/simulation/results.csv --summary reports/simulation_results.json
.venv\Scripts\python.exe -m reviewlens.plots --evaluation reports/evaluation_results.json
```

Comparisons require one run per model/fold/role. Use a directory containing only the intended experimental run. Both learned text methods must provide complete E2 target and validation predictions for the default simulation.

The simulator uses the already generated shared batch IDs. Matching random controls average **per-draw absolute errors**, rather than taking the error of an averaged rating. Empty retained groups have undefined ratings and explicit failure frequencies.

## Review requests before final freeze

1. Review the near-duplicate definition, family grouping, and fold hashes.
2. Agree on the extended CSV contract and common run_id convention.
3. Verify the positive class and threshold helper in your first pilot.
4. Record review in the PR before treating candidate manifests as the final frozen protocol.

## Actual limits

OR/CG describe source generation, not independently verified honesty. No product IDs exist. Simulated group reference averages are not verified real product ratings. Additional industries and newer generators remain future validation work.

## Verification checkpoint

Twenty-one correctness tests pass, including a fully synthetic end-to-end CLI flow and split-tampering rejection. A separate full-data process reproduced all 15 artifact hashes with a different Python hash seed. Reversed input order reproduced the identical 7,000-batch hash. See reports/reproducibility_check.json and reports/shiva_status.json.
