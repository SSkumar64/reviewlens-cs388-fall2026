# Exploratory error analysis

Run `.venv\\Scripts\\python.exe scripts/analyze_errors.py` after reproducing reviewlens_v1_1_cpu. The script reads saved predictions without changing or refitting models. Complete aggregate evidence is in reports/error_analysis.json. This stage follows the frozen test runs and is exploratory.

Every one of 40,405 prepared reviews contributes once per model from its held-category fold. Counts below use threshold 0.5. Preservation statistics elsewhere use validation-selected thresholds, so don't mix the two up.

| Word tokens | Reviews | TF-IDF errors | MiniLM errors |
|---|---:|---:|---:|
| 1-29 | 15,683 | 2,343 (14.94%) | 4,521 (28.83%) |
| 30-99 | 15,937 | 842 (5.28%) | 3,365 (21.11%) |
| 100+ | 8,785 | 253 (2.88%) | 1,102 (12.54%) |

Unicode word tokens and fixed descriptive bands are separate from the registered training-defined length quartiles. The rates show associations, and the label and category mix differs between bands, so they don't isolate a causal effect of length.

TF-IDF has 798 false positives and 2,640 false negatives. MiniLM has 3,660 and 5,328. Of 9,202 disagreements, TF-IDF alone is correct 7,376 times and MiniLM alone 1,826 times. Both models err on 1,612. High-confidence errors (score <=0.1 or >=0.9) number 441 and 1,027 respectively. Confidence is not source verification.

A repeated lowercase four-word sequence appears in 6,686 texts: 5,141 CG and 1,545 OR. TF-IDF error is 7.06% in that group and 8.80% without repetition; MiniLM error is 17.45% and 23.19%. Because the class and length mix differs between the groups, we can't say repetition causes the improvement.

## Assistant-assisted examples

We inspected complete texts for cases 001, 005, 006, 011, 016, 026, 036, 051, 055, 056, 061, 066, 076, and 086 from the private 100-case pack. The set covers both models and has contrasting failures and successes. We picked it to illustrate, so it does not estimate how common each error type is. Review text stays local. The original 100 cases contain 80 errors and 20 successes sampled by model/category; all human coding fields remain blank.

| Case | Observed outcome | Paraphrase or interpretation |
|---|---|---|
| 006 | OR, TF-IDF CG score .602 | Repeat-purchase sandal endorsement becomes a false positive. |
| 036 | CG, TF-IDF score .053 | Ordinary shipping/condition boilerplate becomes a false negative. |
| 051 | CG, MiniLM score .017 | Short book endorsement becomes a confident false negative. |
| 055 | CG, MiniLM score .919 | Repeated ending comments are detected correctly. |
| 066 | OR, MiniLM score .551 | Ice-cream-maker review with embedded video markup becomes a false positive. |
| 026 | OR, TF-IDF score .844 | Brief negative movie review with a positive scenery detail is excluded at classification threshold. |

These cases suggest that controlled work on formatting and length would be worthwhile. They don't show why any model made a decision. This earlier assistant-assisted pass produced no independent annotations from Shiva or Ashok and no agreement statistics. The fixed-sample AI analysis below is a separate exploratory analysis.

## Full-codebook AI analysis (v2)

The user requested that AI redo the 40 assigned cases and close the technical work. The fixed sample is unchanged: two errors per model/category, selected before coding. Local `qwen3.5-coder:latest` (temperature 0, seed 42) received review text and the full codebook, without benchmark labels, predictions, scores or the supplied 20-case annotations. Every supported tag could apply. Source-segment evidence was checked; short text uses fewer than 30 whitespace-separated words. Verified MiniLM truncation uses the pinned tokenizer and input limit of 256, including special tokens.

| Tag | Cases out of 40 |
|---|---:|
| detailed_experience | 26 |
| generic_language | 32 |
| lexical_style | 3 |
| mixed_sentiment | 11 |
| other_unclear | 0 |
| repeated_wording | 7 |
| short_text | 20 |
| truncation | 4 |

The truncation union contains 3 model-assessed visible source cutoffs and 1 mechanically verified MiniLM input-limit cases, with 0 overlap. Missing punctuation alone does not count as a visible cutoff. Exact evidence alignment does not establish semantic accuracy. These selected-error counts are exploratory, overlap, and do not estimate population prevalence or causes of classifier errors.

### Correction and preserved evidence

The first AI runner omitted visible cutoffs from the original codebook's truncation definition. After the supplied 20-case sheet disagreed with that run, we corrected the implementation and reran all 40. This is a post-hoc method correction, not a preregistered annotation experiment. The supplied labels never entered v2 prompts or served as a matching target. Other semantic tags could also change because the full prompt was revised.

`reports/ai_assisted_coding_v1.json` preserves the original aggregate receipt; `scripts/label_ai_reviews.py` preserves the original executed runner. `reports/ai_assisted_coding.json` is the current v2 aggregate. It records the exact model digest, source/manifest/codebook/runner hashes and truncation subtypes. Both completed private CSVs, caches, notes and evidence remain under ignored `outputs/`. The original 100-case pack and both blank workbooks/CSVs remain byte-identical. Classifier, threshold, simulation and population-diagnostic numbers did not change.

Reproduce v2 only with the original private pack, matching manifest, installed local model and cached pinned tokenizer:

```powershell
.venv\Scripts\python.exe scripts/label_ai_reviews_v2.py
.venv\Scripts\python.exe scripts/export_ai_coding_summary.py --version 2 --latex
```

The runner validates cache requests/digests and requires a new directory if inputs differ. Private notes and review text are excluded from Git and the submission ZIP. `ai_assisted` status is deliberately rejected by the genuine two-human command.

<!-- HUMAN_CODING_BEGIN -->
## Independent human coding

The original two-human study was not performed. The user delegated primary coding to AI. A completed 20-case workbook was supplied and preserved, but the user could not confirm human authorship, AI use or independence. It is excluded from human reliability claims. The earlier file-to-file comparison matched zero of 20 complete tag sets; that is a comparison of unverified files, not an inter-rater reliability estimate. We report no human-human or human-AI agreement in the paper.

The user-requested AI analysis supersedes the pending independent-coding task. This does not imply that independent coding was completed. Future genuine two-human work can still use `scripts/human_coding.py prepare` and `analyze --shiva PATH --ashok PATH`, with confirmed independent human CSVs. Frozen assignments and provenance checks remain intact.
<!-- HUMAN_CODING_END -->
