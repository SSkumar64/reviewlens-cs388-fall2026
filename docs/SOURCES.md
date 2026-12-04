# Sources and reading assignments

Primary sources checked while preparing the plan. Read the full relevant sections before citing claims. It is a reading list. The team has not necessarily finished a literature review.

| Source | Role | Owner |
|---|---|---|
| [Salminen et al., Creating and detecting fake reviews of online products (2022)](https://www.utupub.fi/server/api/core/bitstreams/57629f9f-4349-4878-ab55-46fb0bd9f7e6/content) | Dataset construction and benchmark label scope | Shiva |
| [Authors' code and dataset release](https://github.com/joolsa/FakeReviews) | Provenance and acquisition | Shiva |
| [Ribeiro et al., Beyond Accuracy: Behavioral Testing of NLP Models with CheckList (2020)](https://aclanthology.org/2020.acl-main.442/) | Systematic behavioral evaluation | Shiva |
| [Gardner et al., Evaluating Models' Local Decision Boundaries via Contrast Sets (2020)](https://aclanthology.org/2020.findings-emnlp.117/) | Controlled evaluation changes; distinguish label-changing contrasts from invariance tests | Shiva |
| [Reimers and Gurevych, Sentence-BERT (2019)](https://aclanthology.org/D19-1410/) | Frozen sentence representations | Ashok |
| [Wang et al., MiniLM (2020)](https://arxiv.org/abs/2002.10957) | Compressed transformer background | Ashok |
| [all-MiniLM-L6-v2 model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2) | Exact checkpoint, embedding dimension, truncation, intended use | Ashok |
| [Geifman and El-Yaniv, Selective Classification for Deep Neural Networks (2017)](https://arxiv.org/abs/1705.08500) | Retention/error tradeoffs; do not claim its guarantees for our simple threshold rule | Joint |
| [Guo et al., On Calibration of Modern Neural Networks (2017)](https://proceedings.mlr.press/v70/guo17a.html) | Optional calibration extension | Joint |
| [Microsoft MarkItDown](https://github.com/microsoft/markitdown) | Document-conversion dependency | Ashok |

The seven research papers above are candidates within the handout's suggested literature range. Cite only relevant work that has actually informed the final report; model cards and tooling references are useful additional attributions.

## Course sources

- [Current handout](https://static.us.edusercontent.com/files/xCtqAfeCX4kHrMTF2KxskIn2)
- [NeurIPS 2026 template](https://media.neurips.cc/Conferences/NeurIPS2026/Formatting_Instructions_For_NeurIPS_2026.zip)
- [Older example report 1](https://www.cs.utexas.edu/~gdurrett/courses/online-course/project-ex-1.pdf)
- [Older example report 2](https://www.cs.utexas.edu/~gdurrett/courses/online-course/project-ex-2.pdf)

Use the older reports for structure and analysis only. Their format and page requirements are out of date.

## Evaluation implementation references

- [scikit-learn average precision](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.average_precision_score.html): CG ranking metric convention.
- [scikit-learn ROC AUC](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.roc_auc_score.html): ranking metric implementation; undefined single-class populations are reported explicitly.
