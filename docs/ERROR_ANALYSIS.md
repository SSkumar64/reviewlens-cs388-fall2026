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

These observations motivate controlled formatting/length work. They do not establish why any model made a decision. This earlier assistant-assisted analysis did not produce independent Shiva/Ashok annotations or agreement statistics. The current manual-coding workflow below adds a separate study after the authors supply their own labels.

## AI-assisted primary labels

At the user's request, the 40 primary cases were labeled using local `qwen3.5-coder:latest` (Ollama 0.40.11), temperature 0 and seed 42. This is AI-assisted qualitative coding. Exact source excerpts were validated, with corrections requested when copying failed. Short-text tags use the fixed whitespace-word rule; truncation tags use the cached pinned MiniLM tokenizer and the 256-token input limit. These checks establish source alignment and mechanical rules, not the correctness of every semantic interpretation.

| Tag | Cases out of 40 |
|---|---:|
| generic_language | 36 |
| detailed_experience | 25 |
| short_text | 20 |
| mixed_sentiment | 10 |
| repeated_wording | 5 |
| lexical_style | 5 |
| truncation | 1 |
| other_unclear | 1 |

Multiple tags can apply to a case. Counts describe the fixed stratified error sample, not population prevalence or causes of model errors. `reports/ai_assisted_coding.json` records the aggregate results, exact model digest, input/codebook hashes and original runner hash. `scripts/label_ai_reviews.py` preserves that executed runner byte-for-byte. Case-level labels, evidence, notes, model responses and completed workbooks remain outside Git so Ashok can code his 20 cases independently. No human agreement has been calculated. A later comparison with Ashok must be described as human-AI agreement, with its own validation path.

<!-- HUMAN_CODING_BEGIN -->
## Independent human coding

The original two-human study has not been performed. The user delegated the 40 primary labels to AI as disclosed above; Ashok's 20-case independent coding remains pending. No agreement statistic is available yet. `configs/human_coding.json` is the codebook and `reports/human_coding_manifest.json` freezes the assigned IDs. The original 100-case pack remains unchanged. The instructions below are retained for genuine two-human coding; they must not be used to relabel the AI output as human work.

Each coder fills only their own sheet without seeing the other's labels or AI tag suggestions. Set `reviewed` to `yes`, enter one or more exact tag codes separated by semicolons, and add private notes. Save the workbook, then export only its `Cases` sheet as CSV UTF-8. For `other_unclear`, a brief note is required.

Prepare or verify the private templates with `.venv\Scripts\python.exe scripts/human_coding.py prepare`. Existing matching annotation files are preserved. Once both exported CSVs are complete, run:

```powershell
.venv\Scripts\python.exe scripts/human_coding.py analyze --shiva outputs/human_coding_20261130/shiva_completed.csv --ashok outputs/human_coding_20261130/ashok_completed.csv
```

This rejects missing/duplicate IDs, incomplete rows, unknown tags and changed source provenance before publication. It appends IDs/tags/counts/agreement to `reports/error_analysis.json`, replaces this section with observed results, and writes `report/human_analysis.tex`. Private review text and notes are excluded. Rebuild and inspect the report after adding genuine results. The optional AI draft-tag step is not needed for this independent coding workflow.
<!-- HUMAN_CODING_END -->
