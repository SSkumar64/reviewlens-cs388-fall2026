# Technical approach and shared interfaces

## Architecture

```mermaid
flowchart LR
  A[Official CSV] --> B[Audit and deduplicate]
  B --> C[Frozen manifests]
  C --> D[Metadata and TF-IDF]
  C --> E[Frozen MiniLM and classifier]
  D --> F[Held-out predictions]
  E --> F
  F --> G[Category and rating-group metrics]
  F --> H[Paired rating simulation]
  D --> I[Local CSV demonstration]
  E --> I
  J[Source documents] --> K[Microsoft MarkItDown]
  K --> L[Local searchable notes]
```

MarkItDown extracts supporting documents. Parse review CSVs as structured tables and never flatten training data into Markdown.

## Current implementation boundary

Implemented: download/profiling/document conversion, family-aware data preparation, candidate manifests, evaluation/threshold/bootstrap utilities, simulation preparation/controls, and preparation plots. Ashok’s models, pinned embeddings, training CLI, and local demo are now implemented as well. The handoff records tested command contracts.

| Module | Owner | Responsibility |
|---|---|---|
| src/reviewlens/data.py | Shiva | Validation, normalized identity, deduplication |
| src/reviewlens/splits.py | Shiva | Split manifests and overlap checks |
| src/reviewlens/metrics.py | Shiva | Classification and subgroup metrics |
| src/reviewlens/simulation.py | Shiva | Paired batches, filtering, rating error |
| src/reviewlens/models.py | Ashok | Common wrapper and M0-M3 |
| src/reviewlens/embeddings.py | Ashok | Frozen encoder and cache |
| src/reviewlens/train.py | Ashok | Fit/tune/predict CLI and run manifests |
| src/reviewlens/demo.py | Ashok | CSV demonstration |
| src/reviewlens/plots.py | Shiva, Ashok reviews | Aggregate figures |
| report/ | Joint; Shiva integrates | NeurIPS report |

## Row contract v1

Processed fields: row_id (full SHA-256 of normalized text), text (original), category, rating (integer 1-5), label (OR/CG), y (0/1), raw_row_number, family_id, n_words.

Shiva owns this interface. Changes require agreement. Preserve dropped-duplicate/conflict provenance. Processed rows stay in ignored data/processed/.

## Split contract

Columns: protocol_version,dataset_sha256,fold_id,row_id,family_id,role.

Roles: train,validation,source_control_test,target_test; E1 uses test instead of E2's two test roles. Each included row has at most one role per fold. No family crosses roles. Quarantined rows are audited separately. Shiva shares counts/hashes; Ashok trains from those manifests.

## Prediction contract

Columns: protocol_version,run_id,model_id,fold_id,role,row_id,category,rating,y_true,score_cg,y_pred_05,threshold_selected,excluded_selected.

Scores must be finite in [0,1]. Select predict_proba columns by class identity rather than assumed position. Fixed classification and selected-threshold filtering are separate fields. Keep raw text out of predictions. Save row-level outputs under ignored outputs/predictions/.

## Model contract

Wrappers support fit(train_rows), predict_score(rows), save(path), load(path). Artifacts record label mapping, preprocessing, selected C/threshold, training-ID hash, package versions, and encoder revision where applicable. The demo loads locally trained project artifacts; it must not deserialize arbitrary uploaded model files.

## Simulation contract

Per batch/method: simulation_id,category,direction,reference_seed,n_or_reference,n_cg_added,actual_contamination_fraction,model_id,threshold_policy,n_retained,n_or_removed,n_cg_removed,reference_mean,raw_mean,filtered_mean,absolute_error,all_filtered.

Save the shared sampled row IDs separately. filtered_mean is null when no reviews remain. All means use actual supplied star ratings.

## Demonstration

Input: local UTF-8 CSV with text; optional rating, category, group_id. Validate ratings and show invalid-row counts. Without ratings show scores only. A supplied group_id may identify a product/business; the source benchmark cannot supply such identities.

Output:
- Per-review generated-source scores and retained/flagged status.
- Threshold slider, selected value, and retain-all option.
- Original and estimated filtered averages, counts, rating distributions, and category summaries where supported.
- Retained/flagged views and scored CSV export.
- Unknown-category indication, model identity, and benchmark-label explanation.
- Explicit insufficient-retained-reviews state for empty results.
- Optional linear feature contributions as model evidence, not proof of dishonesty.

## Planned commands

Preparation, evaluation, simulation, plots, training, embeddings, and the demo are implemented. See SHIVA_HANDOFF.md for complete runnable commands:

```text
python -m reviewlens.prepare --config configs/protocol.json
python -m reviewlens.train --experiment iid --model tfidf
python -m reviewlens.train --experiment loco --model minilm --all-folds
python -m reviewlens.evaluate --predictions outputs/predictions
python -m reviewlens.simulate --config configs/protocol.json
streamlit run src/reviewlens/demo.py
```

Agree on command names at the first integration checkpoint and then maintain the contract.

## Research correctness checks

Validate malformed rows/conflicting labels; prove no row/family overlap or target training rows; verify score orientation and metrics on a hand-worked fixture; test threshold boundaries and retain-all fallback; verify zero attack, oracle recovery, attack direction, random removal, and all-filtered simulation cases; compare demo means/counts against the same fixture.

Add a test only if it protects something that affects correctness.
