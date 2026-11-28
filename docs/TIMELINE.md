# Delivery timeline

All dates are 2026, America/Chicago. Hard deadline: **Friday, December 4, 11:59 p.m.** Target upload: **8 p.m.**

| Date | Shiva: data/evaluation | Ashok: models/demo | Shared milestone |
|---|---|---|---|
| Fri Nov 27 | Read data card, claim tasks | Check environment, claim tasks | Agree on scope/protocol/workflow. |
| Sat Nov 28 | Audit, deduplicate, freeze splits | Model API and baseline pipeline | Lock shared contracts. |
| Sun Nov 29 | Metrics/subgroup pilot | Baselines and MiniLM cache/pilot | First honest result table; embedding fallback decision by noon. |
| Mon Nov 30 | Simulator/control checks | Complete E1/E2 runs | Required predictions or documented failures. |
| Tue Dec 1 | Simulations and plots | CSV demo | Experiment freeze; shared error analysis. |
| Wed Dec 2 | Data/evaluation/results draft | Models/runtime/demo draft | Complete first report draft. |
| Thu Dec 3 | Figure/statistical cross-check | Small-run reproduction and packaging | Record video, verify unlisted URL. |
| Fri Dec 4 | Final PDF/checklist | README/code ZIP inspection | One team submission by 8 p.m. target. |

## Integration and cutoffs

Spend 15 minutes daily on evidence, handoffs, and blockers. Merge small reviewed tasks. Log the commit/config for every run.

Correctness failures take priority over extensions. After December 1, repair/re-run affected experiments rather than adding a new core domain. After December 2, finish report/video first. Optional capabilities can remain documented future work.

If MiniLM cannot run reliably by November 29 noon, preserve the baseline result set and use a predefined character-TF-IDF comparison while investigating. If the demo is unstable, present reproducible outputs and saved figures. Underperforming methods are analyzed honestly. A December 4 long-running job cannot be the only source of required findings.
