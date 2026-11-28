# Exploratory error analysis

Run `.venv\\Scripts\\python.exe scripts/analyze_errors.py` after reproducing reviewlens_v1_1_cpu. The script reads saved predictions without changing or refitting models. Complete aggregate evidence is in reports/error_analysis.json. This stage follows the frozen test runs and is exploratory.

Every one of 40,405 prepared reviews contributes once per model from its held-category fold. Counts below use threshold 0.5, while preservation statistics elsewhere use validation-selected thresholds. These thresholds must not be confused.

| Word tokens | Reviews | TF-IDF errors | MiniLM errors |
|---|---:|---:|---:|
| 1–29 | 15,683 | 2,343 (14.94%) | 4,521 (28.83%) |
| 30–99 | 15,937 | 842 (5.28%) | 3,365 (21.11%) |
| 100+ | 8,785 | 253 (2.88%) | 1,102 (12.54%) |

Unicode word tokens and fixed descriptive bands are separate from the registered training-defined length quartiles. Rates reflect associations and differing label/category mixtures, not an isolated causal effect of length.

TF-IDF has 798 false positives and 2,640 false negatives. MiniLM has 3,660 and 5,328. Of 9,202 disagreements, TF-IDF alone is correct 7,376 times and MiniLM alone 1,826 times. Both models err on 1,612. High-confidence errors (score <=0.1 or >=0.9) number 441 and 1,027 respectively. Confidence is not source verification.

A repeated lowercase four-word sequence appears in 6,686 texts: 5,141 CG and 1,545 OR. TF-IDF error is 7.06% in that group and 8.80% without repetition; MiniLM error is 17.45% and 23.19%. Different class/length mixtures prevent interpreting this as a causal improvement from repetition.

## Assistant-assisted examples

We inspected complete texts for cases 001, 005, 006, 011, 016, 026, 036, 051, 055, 056, 061, 066, 076, and 086 from the private 100-case pack. The set spans both models and contrasting failures/successes. It is illustrative, not a random estimate of error-type prevalence. Review text remains local. The original 100 cases contain 80 errors and 20 successes sampled by model/category; all human coding fields remain blank.

| Case | Observed outcome | Paraphrase or interpretation |
|---|---|---|
| 006 | OR, TF-IDF CG score .602 | Repeat-purchase sandal endorsement becomes a false positive. |
| 036 | CG, TF-IDF score .053 | Ordinary shipping/condition boilerplate becomes a false negative. |
| 051 | CG, MiniLM score .017 | Short book endorsement becomes a confident false negative. |
| 055 | CG, MiniLM score .919 | Repeated ending comments are detected correctly. |
| 066 | OR, MiniLM score .551 | Ice-cream-maker review with embedded video markup becomes a false positive. |
| 026 | OR, TF-IDF score .844 | Brief negative movie review with a positive scenery detail is excluded at classification threshold. |

These observations motivate controlled formatting/length work. They do not establish why any model made a decision. No independent Shiva/Ashok annotations or inter-annotator agreement were produced. The earlier optional two-coder plan is replaced for this execution by reproducible full-population diagnostics plus disclosed case inspection. Independent coding can be added after real annotation; it is not invented to close a task box.
