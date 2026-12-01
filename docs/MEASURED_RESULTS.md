# Measured results checkpoint

All figures and tables below come from the completed run reviewlens_v1_1_cpu. OR/CG are benchmark source labels, not verified honesty. No test outcome was used to change the registered settings.

## Classification

| Model | Ordinary test accuracy | Ordinary test CG F1 | Source-control mean CG F1 | Unseen-category mean CG F1 | Target minus source |
|---|---:|---:|---:|---:|---:|
| Majority | 0.5004 | 0.0000 | 0.0000 | 0.0000 | +0.0000 |
| Metadata | 0.6922 | 0.6922 | 0.6894 | 0.6836 | -0.0058 |
| MiniLM | 0.8084 | 0.8074 | 0.8115 | 0.7660 | -0.0454 |
| TF-IDF | 0.9437 | 0.9429 | 0.9433 | 0.9095 | -0.0338 |

Source-control/target means use the same trained model within each fold. The ordinary split has a different training composition; it is contextual, not a size-controlled causal comparison.

Paired fixed-category CG-F1 difference (MiniLM minus TF-IDF): **-0.1434**, 95% family-bootstrap interval **[-0.1483, -0.1386]**. This describes the fixed corpus/categories, not arbitrary new industries.

The lexical model outperforms this frozen semantic representation on this benchmark. The length/rating baseline is above the majority control, suggesting that simple source-associated signals deserve attention. These comparisons do not identify a universal deception mechanism.

## Preservation of original reviews

| Model | Star group | OR support | OR excluded | Exclusion rate |
|---|---|---:|---:|---:|
| TF-IDF | 1-2 | 2,097 | 39 | 1.86% |
| TF-IDF | 3 | 1,834 | 49 | 2.67% |
| TF-IDF | 4-5 | 16,284 | 652 | 4.00% |
| MiniLM | 1-2 | 2,097 | 67 | 3.20% |
| MiniLM | 3 | 1,834 | 74 | 4.03% |
| MiniLM | 4-5 | 16,284 | 663 | 4.07% |

The 5% design constraint applies to overall source-validation OR exclusion; it is not a guarantee for target categories or each star group.
Target category/model combinations above 5% OR exclusion: **5** (listed in the JSON summary).

## Simulated rating manipulation

At 50 added CG reviews per 50 OR reference reviews (50% contamination):

| Injection | Method | Mean absolute star error | Mean retained share |
|---|---|---:|---:|
| positive | none | 0.2545 | 100.00% |
| positive | TF-IDF | 0.0658 | 55.41% |
| positive | MiniLM | 0.1931 | 77.39% |
| positive | random_matched__tfidf_logreg | 0.2549 | 55.41% |
| positive | random_matched__minilm_logreg | 0.2543 | 77.39% |
| positive | oracle | 0.0000 | 50.00% |
| negative | none | 1.3852 | 100.00% |
| negative | TF-IDF | 0.3362 | 54.72% |
| negative | MiniLM | 1.0841 | 78.67% |
| negative | random_matched__tfidf_logreg | 1.3859 | 54.72% |
| negative | random_matched__minilm_logreg | 1.3859 | 78.67% |
| negative | oracle | 0.0000 | 50.00% |

Without added CG reviews, no filtering has zero reference error by definition. Selected filters can still remove OR rows and shift the average:

- TF-IDF: mean star error 0.0220; retained share 96.31%.
- MiniLM: mean star error 0.0241; retained share 95.85%.

The positive/negative attack magnitudes differ because the original star distribution is skewed high; raw directional errors are not matched attack-severity estimates. Batches are category-matched simulations, not actual product histories. OR reference means are not objective product-quality truth. Oracle recovery is exact by construction. Conditional batch intervals and repeated use of source reviews must be disclosed.

## Runtime and limitations

Frozen encoding took 276.4 seconds on the recorded CPU configuration. 2,748 of 40,405 reviews (6.80%) exceeded the 256-token limit. Fold classifier timings exclude this separately recorded shared encoding cost.

The source labels compare original Amazon text with an older generator. Success here does not establish detection of paid human reviews, current generators, restaurant/hospital/doctor reviews, or truthful experience. Near-duplicate checks cover the registered lexical rule, not unknown generation families or semantic paraphrases.

## Qualitative analysis status

A private coding pack contains 100 model cases (80 errors, 20 successes; 100 unique reviews). Its original human columns remain blank and preserved. The fixed 40-case derivative now has a disclosed exploratory AI analysis in `reports/ai_assisted_coding.json` and `docs/ERROR_ANALYSIS.md`. The original independent-human study is superseded by the user's AI request. The supplied 20-case file has unconfirmed authorship/independence, so no human agreement result is claimed. Classification and simulation numbers above are unchanged.

## Evidence

- reports/evaluation_results.json: complete populations, per-category/rating/length outcomes, and 21 per-fold paired comparisons.
- reports/results_summary.json: compact observed outcome tables.
- reports/macro_category_comparison.json: paired overall fixed-category comparison.
- reports/simulation_results.json: category/condition/control results and conditional batch intervals.
- reports/runs/reviewlens_v1_1_cpu/: settings, selection, timings, and artifact hashes.
- reports/figures/: measured result plots.
- outputs/analysis/human_error_coding.csv: private review text and blank human tags (not committed).
