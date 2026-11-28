# ReviewLens project plan

Planning date: November 27, 2026. All dates and milestones use America/Chicago time. This document describes proposed work; the verified preparation work is listed at the end.

## 1. Purpose and main track

**Main track: Behavioral Evaluation and Robustness.**

Study how generated-review detectors behave when the product category changes and when filtering affects negative versus positive ratings. Use a controlled manipulation experiment to connect detection errors to a downstream rating outcome.

Primary question: **Do detectors trained on some product categories generalize to an unseen category, and can filtering reduce distortion while retaining original criticism?**

The benchmark supports source classification: original Amazon reviews versus GPT-2-generated reviews. It does not provide independently verified truthfulness for every original review. We will make claims at that level and describe broader fraud detection as future validation work.

## 2. Testable hypotheses

| ID | Hypothesis | Evidence that would support or contradict it |
|---|---|---|
| H1 | Within-category results overestimate performance on unseen categories. | Compare source-control and target-category scores for the same trained model across ten folds. |
| H2 | Frozen sentence embeddings transfer differently from lexical TF-IDF features. | Compare both on identical splits, label definitions, thresholds, and metrics. Either representation may win. |
| H3 | Filtering errors differ between original low-star and high-star reviews. | Report OR exclusion rates separately for 1–2, 3, and 4–5 stars, with group counts. |
| H4 | Validation-selected thresholds can reduce rating distortion at a cost in coverage. | Compare unfiltered, model-filtered, random-removal, and oracle-reference averages under the same simulated attacks. |

We will not rewrite hypotheses after seeing test results. Negative results are reportable.

## 3. Core scope

1. Audit the fixed public dataset; document provenance, missingness, duplicates, and rating/class balance.
2. Freeze row IDs, train/validation/test manifests, the configuration, and the evaluation rules.
3. Run a majority control, metadata-only logistic regression, TF-IDF logistic regression, and frozen MiniLM embeddings with logistic regression.
4. Evaluate ordinary splits and ten leave-one-category-out folds, including source-domain controls.
5. Analyze performance by category, rating group, review length, and threshold. Use sample sizes and uncertainty estimates.
6. Simulate adding positive or negative generated reviews to category-matched original-review groups; evaluate average-rating recovery and review retention.
7. Build a local CSV-based demonstration backed by a real trained model. Show generated-review scores, original/filtered averages, counts, a threshold control, and a CSV export.
8. Produce the required 6–8-page report, reproducible code package, and 5–6-minute presentation.

## 4. Full capability roadmap

This roadmap covers the full ReviewLens feature set and all MarkItDown format support. The roadmap includes every feature below, with implementation priorities and release gates. A capability appears as completed only after its acceptance evidence exists.

| Priority | Capability | Completion gate |
|---|---|---|
| P0 | Dataset provenance, checksums, audit, splits | Both teammates reproduce the same audit and split hashes. |
| P0 | Baselines and frozen embedding comparison | Saved held-out predictions and model/runtime metadata. |
| P0 | Category transfer and rating-group analysis | Ten completed folds or an explicitly documented reduced-scope result. |
| P0 | Threshold and rating-manipulation evaluation | Validation-only selection and paired simulation comparisons. |
| P0 | Report, video, submission package | Course checklist passes; results trace back to run artifacts. |
| P1 | CSV demonstration with threshold slider and export | Outputs match the saved model, handle invalid rows, and expose empty-filter cases. |
| P1 | Error explanations for linear model | Display weighted features as model evidence; verify against model coefficients. |
| P1 | Formatting/typo robustness checks | Define inherited benchmark labels and manually verify a sample of edits. |
| P1 | Batch analysis and category/rating charts | Counts and means agree with a hand-calculated synthetic fixture. |
| P2 | Probability calibration | Separate calibration data; compare adjusted scores with original scores using Brier score and reliability plots. |
| P2 | Character-feature or ensemble extension | One predefined ablation with the same evaluation protocol. |
| P2 | Newer generator transfer | Document generator/source provenance and product/rating matching. |
| P2 | Restaurant/doctor/hospital transfer | Obtain a suitable independently characterized dataset first; evaluate each domain separately. |
| P2 | Additional document/media ingestion | Use the MarkItDown capability matrix and record format-specific validation. |

P0 is the grade-critical research scope. P1 follows once the required runs are healthy. P2 begins only if the results and first report draft are complete by December 2. This is a delivery order, not a claim that all extensions are already implemented.

## 5. Contribution and analysis

The contribution is a controlled comparison connecting three outcomes: category transfer, preservation of original criticism, and rating distortion. A classifier plus one overall accuracy number would not answer the question.

Expected analysis includes a transfer matrix, per-rating OR exclusion rates, length effects, threshold-versus-retention curves, and simulation error plots. Independently code a fixed sample of failures, including false alarms and missed generated reviews. Summarize the frequency of each error type before choosing illustrative examples.

## 6. Practical boundaries

- Use one accessible dataset and one frozen embedding model initially.
- Do not scrape live shopping or medical sites for the core project.
- Category-level simulated batches are not actual product histories; this file has no product IDs.
- The original mean is an experimental reference, not a measure of objective product quality.
- The model estimates a benchmark source label, not proof that a reviewer is lying.
- Avoid replacing “OR” with “verified genuine” in figures or the interface.
- An attractive demo supports the presentation; experiment quality and analysis drive the research report.

## 7. Compute and fallback plan

Classical models should be runnable on ordinary CPU hardware; benchmark actual fit time and memory before full runs. Encode reviews once with a fixed MiniLM revision, cache embeddings by text hash, and reuse them across folds. Record truncation, batching, device, and encoder revision.

If embedding preparation cannot be made reliable by November 29 noon, record the failure and use word and character TF-IDF comparisons for the first complete result set. Reintroduce MiniLM only after the baseline report tables are available. No new paid API dependency is necessary for the core project.

## 8. Risks and decisions

| Risk | Response |
|---|---|
| The detector learns old generator artifacts | Restrict conclusions to the benchmark; discuss generator transfer explicitly. |
| Source or near-duplicate leakage | Deduplicate before splitting, audit overlap, freeze manifests, document remaining provenance limits. |
| Test-driven iteration | Select using source validation only; record all protocol changes and separate pilot from final runs. |
| Rating imbalance | Include metadata control and report rating-group counts and separate outcomes. |
| Filtering changes ratings even with no added attack | Include a zero-injection condition and matched random-removal control. |
| Too much implementation | Freeze P0 first, time-box the demo, and keep December 2–4 for communication and verification. |

## 9. Current verified preparation

- Primary dataset downloaded from the authors' OSF download endpoint.
- Schema, raw row count, class balance, category counts, rating counts, checksum, and normalized duplicates audited.
- MarkItDown dependency setup and local handout extraction are preparation tasks in this repository.
- Research documentation and machine-readable protocol provided.

Training, evaluation, calibration, frontend implementation, and performance claims remain future work. The [task board](TASKS.md) is the status authority.
