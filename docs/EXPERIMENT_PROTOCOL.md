# Experiment protocol v1.1

Status: preparation implemented; candidate manifests await Ashok review before final freeze. No model performance evaluation has run. Constants live in [protocol.json](../configs/protocol.json).

## Labels and questions

OR = 0, CG = 1. The positive class for precision/recall/F1/AUPRC is CG regardless of star rating. score_cg is a generated-source score, not proof of deception.

H1: category transfer. H2: lexical versus semantic representations. H3: preservation of original low-star reviews. H4: rating distortion and filtering coverage. Stars define groups: 1–2, 3, and 4–5.

## Preparation and leakage controls

1. Verify the source SHA-256; preserve the raw CSV unchanged.
2. Validate schema, labels, ratings, categories, and nonempty text.
3. For identity only, Unicode-casefold and collapse whitespace; compute full SHA-256 as row_id. Preserve original text for models.
4. Remove normalized duplicates globally before splitting. Save removed-row provenance; stop on conflicting labels and inspect category/rating conflicts.
5. Audit likely near-duplicate cross-split overlaps before test-score inspection. Task A02 must specify candidate retrieval and a lexical similarity/quarantine rule, save affected IDs, and obtain Ashok's review before freezing splits.
6. No product/reviewer/generation-family IDs exist. Text checks reduce identifiable leakage; they do not establish full source independence.
7. Fit vectorizers, scaling, classifiers, and any learned calibration only on designated training/calibration data.
8. A fixed, frozen encoder may cache embeddings globally without task-label fitting. Pin its revision and acknowledge unknown pretraining overlap.
9. Save manifests, code/config/data hashes, package versions, seeds, and runtime observations.

Do not insert label or category strings into review text. Do not inspect target results to select hyperparameters.

## E1: ordinary benchmark evaluation

Stratify by category and label into 70% training, 15% validation, and 15% test using seed 42. Keep duplicate families together; report realized counts after grouping.

Select settings using validation only; evaluate registered models on identical test IDs. This estimates within-benchmark generalization.

## E2: leave-one-category-out evaluation

For each of ten categories:
- Hold out the entire category as target test.
- Split the other nine categories into 70% training, 15% source validation, and 15% source control test, stratifying by category/label and grouping duplicate families.
- Fit on source training; select C and thresholds on source validation.
- Evaluate the **same trained model** on source control and target test.
- Save predictions, counts, settings, fold identity, and timings.

Target-category text is used only for predefined deduplication audit and fixed-encoder inference. Target labels never inform training or tuning. A category can legitimately train another outer fold, but its own held-out predictions must come from the model that never trained on it.

Freeze candidate grids before final outer runs. Pilot runs are labeled pilot. A substantive protocol change requires a dated decision record and disclosure; do not reuse target results as untouched evidence after selecting settings from them.

Main transfer comparison is paired source-control versus target performance for the same model/fold. Report all categories and equal-weight category macro-averages. E1 has different training composition and is contextual, not a size-controlled causal comparison.

## Registered models and tuning

| ID | Input and classifier | Settings |
|---|---|---|
| M0 | Training-majority control | No learned text features. |
| M1 | Log character/word counts plus one-hot stars; logistic regression | Scale numeric features on training only; C in {0.1,1,10}. |
| M2 | Word TF-IDF plus logistic regression | Unigrams/bigrams; min_df=2; max_features=100000; sublinear_tf=true; no stop-word list; C in {0.1,1,10}. |
| M3 | Frozen all-MiniLM-L6-v2 embeddings plus logistic regression | Normalized 384-dimensional vectors; pin encoder revision, batching, sequence length, and truncation; C in {0.1,1,10}. |

Choose C by validation macro-F1; ties prefer smaller C. max_iter=2000; log convergence issues. No assumption that M3 wins. M1 checks length/rating shortcuts. All models use the same row/split definitions.

Cache embeddings by text hash, encoder revision, and preprocessing configuration. Measure truncation frequency. Record package versions, device, fit/inference time, and practical memory observations.

## Filtering rule

Exclude a review when score_cg >= t.

Fixed comparator: t=0.5. Selected policy: search t=0.05,0.10,...,0.95 plus 1.01 as retain-all fallback. A threshold is feasible when validation OR exclusion <=5%. Among feasible thresholds maximize validation CG recall; ties prefer larger t. Freeze t before source-control/target evaluation.

This empirical source-validation constraint is not a guarantee on another category. Report target violations. Descriptive threshold sweeps cannot justify choosing a favorable test point. Scores are not assumed calibrated. Calibration is a separate extension with separate designated calibration data.

## Metrics and uncertainty

Classification: accuracy, balanced accuracy, CG precision/recall/F1, macro-F1, AUROC, AUPRC, confusion counts, and class support. Declare undefined-metric handling.

Filtering:
- OR exclusion = excluded OR / total OR.
- CG removal = excluded CG / total CG.
- Coverage = retained / total reviews.
- Retained OR fraction = retained OR / all retained; undefined when none remain.
- Report OR exclusion by category, stars (1–2,3,4–5), and training-defined length quartiles.

Use 1,000 paired bootstrap replicates and 95% intervals. Resample review/family units within category/label and apply the same resample to compared models. Macro-category intervals average results across the **fixed ten categories**. They describe corpus sampling variability, not all possible domains. Discuss outer-fold dependence and missing provenance.

## E3: controlled rating manipulation

There are no product IDs. Construct **simulated category-matched groups** from held-out E2 target rows.

For each category and 100 replicate IDs:
1. Sample 50 distinct OR reference rows; their average stars is R_ref.
2. Add m CG rows, with m in {0,5,15,50}. Positive injection draws 4–5 stars; negative draws 1–2.
3. The zero-injection condition is shared across directions.
4. No replacement within a batch; reuse across independent seeded batches is permitted and disclosed.
5. Check eligible strata first; if insufficient, use one predefined reduced count across compared methods and disclose it.
6. Use the identical sampled IDs for every method.

Generated fractions are m/(50+m): 0%, approximately 9.1%, approximately 23.1%, and 50%. These are experimental contamination levels, not observed fraud prevalence.

Compare no filtering; M2/M3 at fixed and validation-selected thresholds; random removal matched to each model's removed count, averaged over 20 seeded draws; and oracle removal of all CG rows.

Rating error = abs(mean(retained stars)-R_ref). Report paired improvement over no filtering, coverage, OR exclusion, CG removal, and all-filtered frequency. All-filtered groups have undefined means and explicit failure counts; never silently substitute the reference. Oracle recovery is exact by construction.

R_ref is the average of a benchmark OR group, not verified product quality. Simulated batches do not represent actual product histories. Bootstrap batch-level paired differences conditional on sampled batches, disclose reuse of underlying reviews, and avoid treating reused review instances as independent real products.

## Error analysis

The immutable original pack contains 80 errors and 20 successes. The Nov 30 manual-coding amendment follows the newer agreed PLAN.md: select 40 errors (two per model/category stratum) for Shiva, with 20 nested overlaps (one per stratum) independently coded by Ashok. This replaces the older 40-shared-case plan before manual coding begins. Seeded SHA-256 ranking freezes assignments in reports/human_coding_manifest.json. The codebook in configs/human_coding.json defines generic language, detailed experience, short text, truncation, mixed sentiment, repeated wording, lexical style and other/unclear. Preserve initial labels; report exact tag-set and per-tag binary agreement before any reconciliation. Counts describe the stratified error sample, not population prevalence. No experimental model settings or test results change.

Textual patterns are observed associations, not proof of model reasoning. Store row-level excerpts in reports/private/. Use minimal attributed quotations in the report.

## Extensions and completion

Formatting/typo tests, character-feature ablations, calibration, newer generators, and new industries are extensions with separate acceptance criteria. Do not delay the December 2 draft.

Save predictions, metrics, threshold decisions, batch IDs, seeds, source/config/model revisions, and run manifests. A teammate reproduces a small run before packaging. No model results currently exist.

## Implemented near-duplicate rule and artifact provenance

Before inspecting model test scores, v1.1 registers word-trigram set Jaccard >=0.85 for reviews with at least ten word tokens, exact nonempty token sequences for shorter reviews, connected-component families, and source quarantine for a family intersecting a held-out category. The global-frequency prefix index is only candidate retrieval; every retained edge receives an exact Jaccard check. Under the shared global shingle order, a qualifying pair’s first common shingle lies in both prefixes of length n-ceil(t*n)+1. The length filter retains pairs with smaller cardinality >=ceil(t*larger cardinality). Tests compare indexed results against exhaustive pair checking. Semantic paraphrases are outside this rule.

Family assignment is deterministic; stratified family allocation minimizes incremental squared deviation from category/label role targets. All processed rows and manifests are hashed, and the evaluator/simulator verify these hashes before accepting predictions. Row contracts add family_id and n_words; run_id groups the same experimental run across folds.
