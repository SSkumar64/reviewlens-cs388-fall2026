# Report and video plan

## Seven-page content target

Use the [official NeurIPS 2026 template](https://media.neurips.cc/Conferences/NeurIPS2026/Formatting_Instructions_For_NeurIPS_2026.zip). The supplied template is local and not redistributed in this public planning repository.

| Pages | Content | Lead |
|---|---|---|
| 0.75 | Title/authors/video link, abstract, introduction, track/question | Joint |
| 0.75 | Related work | Joint |
| 0.75 | Dataset, labels, cleaning, splits | Shiva |
| 1.0 | Models, tuning, thresholds, reproducibility | Ashok |
| 0.75 | Evaluation/manipulation protocol | Shiva |
| 2.0 | E1/E2/E3 findings, plots, subgroup/error analysis | Joint |
| 1.0 | Discussion, limitations, conclusion | Joint |

References follow content and do not count toward the 6 to 8 pages. Adjust the page allocations to what we actually find, and don't write results before running experiments.

## Planned visuals

1. Dataset/split support and model settings.
2. Main classification table: within-benchmark/source-control/target.
3. Category transfer comparison.
4. OR exclusion by star group and threshold policy.
5. Simulation rating error versus contamination with coverage/failure counts.
6. Error taxonomy frequencies plus representative examples.

Combine panels to fit. Captions define population, metric, threshold, support, and uncertainty. Invented illustrative values never appear as results.

## Writing limits and terminology

Use original review, generated review, simulated review group, and reference average. Explain source-label versus honesty limits, old generator artifacts, missing product IDs, unknown encoder pretraining, and truncation. Text patterns are associations and do not explain what happens inside a model. Discuss the methods that failed as well as the ones that worked.

## Video: target 5:30

| Time | Content | Speaker |
|---|---|---|
| 0:00-0:40 | Motivation, question, track | Shiva |
| 0:40-1:25 | Dataset and label meaning | Shiva |
| 1:25-2:15 | Models/splits/thresholds | Ashok |
| 2:15-3:20 | Transfer and rating-group results | Ashok |
| 3:20-4:20 | Manipulation experiment | Shiva |
| 4:20-4:55 | Working demo or reproducible output | Ashok |
| 4:55-5:30 | Limitations/takeaway/future validation | Joint |

Rehearse with a timer. Preserve methodology and limitations when cutting time. Both teammates should contribute substantively.

## Final verification

Render/inspect every PDF page; verify page count, readable figures/references, video link placement/access, 5 to 6 minute duration, and ZIP contents. Leave dataset and video files out of the Canvas upload.
