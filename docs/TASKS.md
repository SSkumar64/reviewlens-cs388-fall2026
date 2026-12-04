# Two-person task board

Shiva leads data/evaluation; Ashok leads models/demo. Both review the other's work and share analysis, report, and video.

Status: [x] verified complete; [ ] future work. Dates are 2026, America/Chicago. Estimates are person-hours; joint estimates are per person. No model-performance result exists.

## Preparation

- [x] P01: Verify official dataset access, checksum, schema, counts, and duplicates.
- [x] P02: Write protocol, shared interfaces, schedule, and rubric checklist.
- [x] P03: Verify MarkItDown conversion and dependency lock; save conversion manifest.
- [x] P04: Validate helper scripts/documentation and publish the public repository.

## Core assignments

| ID | Owner / reviewer | Deliverable and acceptance criteria | Dependencies | Target | Hours |
|---|---|---|---|---|---:|
| A01 | Shiva / Ashok | Validate/deduplicate data; stable IDs and dropped-row audit reconcile with source | P01 | Nov 28 | 2 |
| A02 | Shiva / Ashok | Near-duplicate audit and frozen manifests; no overlap/target leakage; hashes saved | A01 | Nov 28 | 3 |
| B01 | Ashok / Shiva | ML environment/model API; imports and score orientation checked | P02 | Nov 28 | 2 |
| B02 | Ashok / Shiva | M0/M1/M2; validation-only tuning; predictions/settings/timings saved | B01,A02 | Nov 29 | 3 |
| B03 | Ashok / Shiva | MiniLM cache and M3; revision pinned, truncation logged, pilot saved | B01,A02 | Nov 29 | 4 |
| A03 | Shiva / Ashok | Metrics/subgroups/bootstrap; hand-worked fixture passes; counts included | A02,B02 pilot | Nov 29 | 3 |
| A04 | Shiva / Ashok | Simulator; paired IDs, zero attack, both directions, random/oracle/empty controls | A03,B02 pilot | Nov 30 | 4 |
| B04 | Ashok / Shiva | E1/E2 all registered runs; failures visible and no target-based tuning | B02,B03 | Nov 30 | 3 active |
| A05 | Shiva / Ashok | E3 and figures; identical batches, seeds, coverage/failure reporting | A04,B04 | Dec 1 | 3 |
| B05 | Ashok / Shiva | CSV demo/export; real model, threshold, rating validation, empty handling | B02 | Dec 1 | 3 |
| J01 | Both | Error taxonomy; 80 errors/20 successes, 40 shared codes, counts/agreement | B04 | Dec 1 | 2 each |
| J02 | Both | First integrated seven-page-target report; actual results and limitations | A05,J01 | Dec 2 | 4 each |
| J03 | Both | Cross-review, small-run reproduction, figure/page/link checks | J02 | Dec 3 | 2 each |
| J04 | Both | 5 to 6 minute video; both speak, actual findings, working unlisted link | J02 | Dec 3 | 2 each |
| J05 | Both; one submits | Final PDF/code ZIP; no datasets/video; correct group/assignment | J03,J04 | Dec 4 | 1 each |

Approximate core workload: Shiva 26 hours and Ashok 26 hours, plus contingency and unattended compute. Re-estimate together after the first pilot. Ashok can develop against synthetic rows while Shiva freezes real-data manifests; final fitting waits for A02.

## Full feature roadmap

Begin extensions only after their gate. Scope priority is documented in PROJECT_PLAN.md.

| ID | Owner | Feature | Gate and acceptance |
|---|---|---|---|
| X01 | Ashok | Linear-model explanation | Working demo; weights verified against artifact; wording describes model evidence. |
| X02 | Shiva | Formatting/typo robustness | Healthy core runs; validity-audited transformations and paired metrics. |
| X03 | Ashok | Character-feature/ensemble ablation | Same frozen splits and validation-only tuning; one interpretable comparison. |
| X04 | Shiva | Probability calibration | First draft complete; separate calibration subset, Brier/reliability before/after. |
| X05 | Joint | Modern-generator transfer | Core report complete; documented source labels and matched controls. |
| X06 | Joint | Restaurant/doctor/hospital transfer | Accessible labeled data first; separate domain evaluation and label limitations. |
| X07 | Ashok | All MarkItDown format smoke checks | Tools installed; supported fixtures and capability log; service checks explicitly configured. |
| X08 | Joint | Extra ingestion in demo | CSV demo working; format-specific parsing validation and schema preservation. |
| X09 | Ashok | Batch/category charts and exports | Counts/means agree with hand-worked data; unknown domains indicated. |

## First meeting: 20 minutes

1. Confirm Shiva leads data/evaluation and Ashok leads models/demo.
2. Read label limitations and the track specification together.
3. Agree on protocol v1.0, thresholds, held-out categories, and the simulation reference.
4. Reproduce download/profile utilities on both machines.
5. Start Shiva's data branch and Ashok's models branch.
6. Set a daily 15-minute integration checkpoint and record blockers here.

## Report ownership

Shiva drafts data, evaluation, simulation, and statistical limitations. Ashok drafts models, architecture, runtime, and demo. Both write introduction, related work, synthesis, and conclusion; both review all sections. Contributions should be comparable and documented.

## Shiva implementation checkpoint, November 27

A01 is implemented and verified on the full dataset. A02 candidate manifests are generated and leakage checks pass; Ashok review remains before final freeze. A03/A04 utilities and command interfaces are implemented and tested, and 7,000 shared simulation batches are prepared. Real-model evaluation, E3 outcomes, and A05 result figures await Ashok’s predictions. See [the handoff](SHIVA_HANDOFF.md) and aggregate reports.

## Combined implementation checkpoint, November 27

Ashok B01 to B05 are implemented and verified under the user’s authorization to execute both roles. All 44 model/fold runs, full evaluation, and all 7,000 simulation groups completed. Shiva’s A03 to A05 real-output evaluations and figures now exist. The local demo and saved-artifact parity checks pass; the final suite has 33 checks. See [Ashok handoff](ASHOK_HANDOFF.md) and [measured results](MEASURED_RESULTS.md).

X01 model evidence and X09 batch/group display/export are implemented. J01 independent human coding remains open (100-case private pack prepared). J02 to J05 report, video, and submission remain. Automated execution/review does not imply a personal human signoff.

## Delivery preparation checkpoint, November 27

J01 analysis is now available as full-population exploratory diagnostics plus fourteen disclosed assistant-assisted examples (docs/ERROR_ANALYSIS.md). The original independent two-coder study remains unperformed and no agreement statistic is claimed. J02 has a seven-content-page NeurIPS 2026 review PDF with one reference page. J03 technical checks include source/hash/page/link/ZIP guards and 38 passing local tests; final personal review is still pending. J04 has ten editable slides and a 5:35 two-speaker recording script, as requested by the team. Recording/upload is for Shiva and Ashok. J05 has a verified review ZIP and a finalizer that requires real video details. No Canvas submission is claimed. See SUBMISSION.md for the exact remaining team actions and optional roadmap scope.
