# ReviewLens: remaining-work plan

Agreed by Ashok and Shiva on Nov 29, 2026. Source of truth for task IDs. Each person owns their tasks; each PR is reviewed by the other person's AI tool. Deadline: Fri Dec 4, 11:59 p.m. Central (target 8 p.m.).

## Already implemented

Pipeline, splits, M0-M3 across E1 + E2 (44 runs), E3 simulation (7,000 groups), synthetic tests + CI, the three-tab Streamlit demo, an 8-content-page report draft, video script and slides. Headline numbers: `docs/MEASURED_RESULTS.md`.

Closeout scope (user-directed Dec 1): finish the UI, rerun full-codebook AI analysis, integrate and check the report, update recording materials, and validate delivery files. The proposed independent-human study is superseded, not performed: authorship/independence of the supplied 20-case sheet is unconfirmed. On Dec 4 the user specified Google Vids as the final video host, confirmed five minutes and playback, and clarified that no separate YouTube upload is required. Remaining external steps are team review and Canvas group/submission.

## Task status

- [x] A1 A2 A3 (Ashok) · [x] A4 (Shiva)
- [x] B1 B2 (Ashok) · [x] B3 (both) · [x] B4 (Shiva)
- [x] C1 C2 (implementation + Codex visual review/screenshots) · [x] C3 (Shiva)
- D1 optional/superseded by D2 · D3 superseded/unperformed · [x] D2 D4 (AI-assisted, user-directed)
- [x] E1 E2 E3 (technical integration/claims/layout checks) · [ ] E4 (team's personal read-through)
- [x] F1 (Google Vids recording, duration/playback confirmed) · [ ] F3 (Ashok) · [x] F2 (final files) · [ ] F4 (Shiva)

## Phases at a glance (about 20 hours)

| Phase | When | What happens | Who | Hours (Shiva / Ashok) |
| --- | --- | --- | --- | --- |
| A. Agent setup | Sun Nov 29 | `AGENTS.md`, `CLAUDE.md`, read-block rules, `PLAN.md`. No deletions. | Ashok writes; Shiva reviews | 0.5 / 1.0 |
| B. Reproduce + review | Nov 29-30 | Full run on Ashok's machine (also makes the model files the UI needs), plus a code review | Ashok runs and reviews; each fixes their own area | 0.75 / 3.0 |
| C. UI redesign | Mon Nov 30 | 3-tab Streamlit app, sample loader, results tab | Ashok builds; Shiva tests | 0.5 / 3.5 |
| D. Human error analysis | Tue Dec 1 | Code 40 cases (20 double-coded), agreement, write-up | Shiva leads; Ashok double-codes | 2.5 / 1.5 |
| E. Report final edits | Wed Dec 2 | Claims check, error-analysis results, remove MarkItDown paragraph, AI-use statement, names | Shiva integrates; Ashok reviews | 2.0 / 1.5 |
| F. Video + submit | Dec 3-4 | Record and upload; final PDF and ZIP; Canvas | Ashok records; Shiva builds and submits | 1.5 / 2.0 |

## Phase A: Agent setup (Sun Nov 29)

| ID | Owner (tool) | What to do | Done when |
| --- | --- | --- | --- |
| A1 | Ashok (Claude) | Branch `setup/agents`. Write `AGENTS.md` (under 60 lines): state, docs that matter, never-open list, code map, commands, rules. | A fresh session in either tool states the rules without opening other docs |
| A2 | Ashok (Claude) | `CLAUDE.md` = `@AGENTS.md` + Claude notes. `.claude/settings.json` read-deny rules for large/private paths. Ignore `.claude/settings.local.json`. | Claude refuses to read a denied file |
| A3 | Ashok (Claude) | Add this `PLAN.md`. | Matches the agreed plan |
| A4 | Shiva (Codex) | Review the PR with prompt C2; check Codex picks up `AGENTS.md`; fill in "Codex notes". Make the repo private if you decide to. | PR merged; CI green |

## Phase B: Reproduce and review (Nov 29-30)

Reproduce on CPU, following the README "Reproduce" section: MiniLM encoding took only 276 s on CPU, and staying on CPU keeps the recorded hashes comparable. The run also creates the local `models/` files the UI needs.

| ID | Owner (tool) | What to do | Done when |
| --- | --- | --- | --- |
| B1 | Ashok (Claude) | New venv; CPU PyTorch 2.15.0; `requirements-models.txt`; `pip install --no-deps -e .`. Run download, prepare, simulate batches, embeddings, train, evaluate, simulate in a terminal. Compare with `reports/reproducibility_check.json` and `reports/results_summary.json`. | Hashes and headline numbers match, or every difference is explained in the PR |
| B2 | Ashok (Claude, Opus) | One review of `src/reviewlens/` for correctness bugs only (leakage, score orientation, threshold rule, bootstrap, simulation controls, demo math). File a GitHub issue, most severe first; no fixes yet. | Issue filed |
| B3 | Shiva (Codex) + Ashok | Fix accepted findings in your own area (Shiva: data, splits, metrics, simulation; Ashok: models, embeddings, train, demo). Rerun only affected steps; flag changed numbers for Phase E. | Issue closed; CI green |
| B4 | Shiva | Put the existing private 100-case error pack (`outputs/analysis/human_error_coding.csv`) in Google Drive `reviewlens-shared/private/`. | Ashok can open it |

## Phase C: UI redesign (Mon Nov 30, 3.5-hour cap)

| ID | Owner (tool) | What to do | Done when |
| --- | --- | --- | --- |
| C1 | Ashok (Claude) | Restructure `demo.py` into 3 tabs (see UI plan). "Load sample" draws a seeded set of real reviews from the **local** test split at runtime, so no review text goes into Git. Results tab reads `reports/results_summary.json` and `reports/figures/*.png`. Tests for any new pure logic. | Old and new tests pass; app runs; screenshots in PR |
| C2 | Ashok (Claude) | Design polish: spacing, hierarchy, wording, empty and error states. | Shiva approves screenshots |
| C3 | Shiva (Codex) | Test with the sample button, 3 CSVs (valid; missing ratings; bad rows) and `examples/demo_reviews.csv`. Check one filtered average by hand. | Issues fixed or listed |

**UI plan.** Keep Streamlit and theme color `#28678c`. Sidebar: model picker, threshold slider (defaults to the validation-selected value), retain-all switch.
1. **Score reviews:** paste, upload CSV, or Load sample (200 real reviews, mixed ratings and labels). Scored table with flagged/retained, CSV export, TF-IDF term evidence.
2. **Rating impact:** original vs estimated filtered average as two large numbers, retained/flagged counts, before/after star distribution, an explicit "no filtered average" state. For sample data only, show how many flagged reviews are CG per the benchmark labels.
3. **Results:** headline numbers from `reports/results_summary.json` plus the 4 saved figures, each with a one-line takeaway.

No new dependencies; models load only from local `models/`; keep `demo_logic.py` behavior so its tests still guard the math; keep the honest wording.

## Phase D: Human error analysis (Tue Dec 1)

| ID | Owner (tool) | What to do | Done when |
| --- | --- | --- | --- |
| D1 | Ashok (Ollama, optional) | A script sends 40 cases from the pack to a local 7-8B model with the protocol tag list; draft tags go to Drive `private/`. Runs outside chat, so no agent tokens. | Draft tags file exists |
| D2 | Shiva / Codex | User-directed amendment Nov 30: label the fixed 40 primary cases using local AI, retaining model/input provenance and explicit AI origin. This replaces Shiva's planned manual coding; no independent human completion is claimed. | 40 AI-labeled cases and private workbook/CSV exist; aggregate evidence committed |
| D3 | Ashok | Superseded by the user's Dec 1 AI closeout request. A supplied 20-case sheet is preserved, with authorship/independence unconfirmed. | Unperformed as an independent-human study; no reliability claim |
| D4 | Shiva (Codex) | Integrate full-codebook AI v2 counts and provenance. Disclose the post-hoc truncation correction and exclude the unverified supplied sheet from reliability claims. Preserve v1 and the genuine two-human command. | Aggregate/report agree, private inputs preserved, CI green |

## Phase E: Report final edits (Wed Dec 2)

| ID | Owner (tool) | What to do | Done when |
| --- | --- | --- | --- |
| E1 | Shiva (Codex) | In `report/main.tex`, replace the MarkItDown paragraph with the D4 results; apply B3 number changes; add a short AI-use statement at the end. | Every number traces to `reports/` |
| E2 | Codex, delegated by user | Check models, demo, limitations and numerical claims against frozen evidence. This technical review does not substitute for E4 personal signoff. | Claims checked; no classifier/simulation number changes |
| E3 | Shiva | Rebuild with Tectonic (`scripts/build_report.py`) and read every page. | 6-8 content pages |
| E4 | Ashok | Read the full PDF once as a second check. | Sign-off in PR |

## Phase F: Video, final build, submit (Dec 3-4)

| ID | Owner | What to do | Done when |
| --- | --- | --- | --- |
| F1 | One presenter | Final recording supplied on Google Vids; user confirms five minutes and playback and specifies no YouTube upload. Cover identifies FP-Team 149 and both EIDs; no speaker assignments. | Recording URL and duration/playback confirmed |
| F2 | Shiva | Final PDF and ZIP built with the supplied Google Vids URL, 300-second duration and playback assertion (see `docs/SUBMISSION.md`). | Final files built |
| F3 | Ashok | Check the final PDF and ZIP: first-page link works; no data or video inside. | Sign-off |
| F4 | Shiva | Submit the ZIP on Canvas ("Final Project Report: Team Project") by 8 p.m. Dec 4; save the receipt. | Submitted |

Optional, after F4 only: remove MarkItDown files and move old planning docs and status JSONs to `docs/archive/`.

## How we work with the agents

Both tools read `AGENTS.md` (Claude via `CLAUDE.md`). Claude Code: Sonnet for routine work, Opus for reviews, `/clear` between tasks. Codex: low or medium reasoning effort for routine work, high for reviews, a new session per task.

**Per-task prompt (Codex, C3):**
```
Read AGENTS.md. Do task <ID> from PLAN.md and nothing else, on branch shiva/<task-id>.
Do not open the never-open files. Run long jobs in the terminal and read only their summary.
When done: run the task's "Done when" check and the tests, commit as "<ID>: <summary>",
write a PR description of 10 lines or fewer, then stop.
```

**Per-task prompt (Claude, A1):**
```
Do task <ID> from PLAN.md and nothing else, on branch ashok/<task-id>.
Run long jobs in the terminal and read only their summary. When done: run the task's
"Done when" check and the tests, commit as "<ID>: <summary>", open a PR with gh
with a description of 10 lines or fewer, then stop.
```

**Setup PR review (Codex, C2):**
```
Read AGENTS.md and follow its rules. Task A4: review the setup PR using only
`git diff main...origin/setup/agents`. Check: no files deleted, no data or secrets added,
the never-open list covers the large result files. Reply in at most 15 bullets. Do not change files.
```

**Cross-review (Codex reviewing Ashok, C4; Claude reviewing Shiva, A2):**
```
Read AGENTS.md. Review PR #<n> for task <ID> using only its diff
(`gh pr diff <n>` or `git diff main...origin/<branch>`). Check it against that task's
"Done when" in PLAN.md and the AGENTS.md rules. Reply in at most 15 bullets, most severe first.
Do not change files.
```

**Task workflow:** pull `main` and start a new session → task prompt → the human runs the done-when check → the other person's tool reviews → merge, ticking the task in this file in the same PR.

**Coordination:** one small PR per task; CI green before merging; PR descriptions say whether any reported number changed. Google Drive `reviewlens-shared/` holds `private/` (error pack, draft tags, coding sheets) and optional `models/`; no Drive paths in code. Data, model files, private excerpts and local AI settings stay out of Git. Keep AI co-author lines in commits; the report ends with an AI-use statement.

## Open questions

- [x] Shiva created Drive `reviewlens-shared/private/`; the original coding CSV is shared directly with Ashok as a reader.
- [x] Repository made private with Shiva's approval; Ashok retains write access.
- [x] Shiva's workspace has Tectonic; the current draft was rebuilt and visually checked.
- [x] Author names confirmed: Shiva Kumar Sriramulugari; Venkata Ashok Kumar Gorantla.

## Log

Blockers from the daily 15-minute check-in go here, newest first.

- Dec 4, clean archive rebuild (Shiva/Codex): exported standalone application/research code, configuration, analysis scripts, scientific aggregates and a dedicated setup README, excluding project repository/commit identifiers, internal task/agent/workflow files, stale report-authoring inputs and private/runtime artifacts. Dependency URLs, model revisions and scientific provenance are preserved. The extracted code compiles and all 63 shipped tests pass; 15 delivery-tool tests pass separately. Both full and code-only archives are checksum/CRC verified and contain identical code. The latest supplied PDF is included unchanged with its actual nine-content-page count and unverified source-build status recorded; the earlier report-build receipt is preserved rather than relabeled as matching it. No numerical experiment results or runtime code changed.

- Dec 4, final delivery clarification (Shiva/Codex): the user clarified that YouTube hosting is not needed and Google Vids is the final video delivery. Updated active task status, build/package handling and submission notes accordingly; final packages have status `final`, with Google Vids and the user-confirmed 300-second duration/playback recorded. The short cited Acknowledgments now leads with coding and edge-case tests while retaining the other documented AI uses. The presentation and experiment results are unchanged. Personal review and Canvas remain external steps; earlier log entries describe the prior delivery assumptions.

- Dec 4, requested final files (Shiva/Codex): finalized the paper and PDF/code ZIP using the supplied Google Vids URL; the user confirms a five-minute recording and signed-out playback. Removed the remaining PDF draft label, retained both authors/EIDs, FP-Team 149 and the short cited Acknowledgments, and preserved the final nine-slide deck. The explicit final-file mode records `final_with_video_host_exception`: the handout still requires unlisted YouTube hosting, so no unlisted-YouTube confirmation or course-video compliance is asserted. The report remains eight content pages plus references; experiment results/style are unchanged. F2 file preparation is complete; personal team review, YouTube hosting and Canvas remain external steps. Repository is public at the user's request.

- Dec 4, requested identity/video revision (Shiva/Codex): added FP-Team 149, Shiva ss237949 and Ashok vg25344 to the existing nine-slide cover; the remaining slide content, native charts/workbooks, images and narration are preserved. Added the supplied Google Vids hyperlink near the top of the report, removed the GitHub URL, and shortened the cited Acknowledgments to two sentences while retaining substantive AI uses. All 72 tests pass; the PDF remains 8 content pages plus references, first-page hyperlink/identity checks pass, and the cover and three native chart workbooks pass rendered/file checks. Google Vids is supported only in review builds; the handout's final unlisted-YouTube and 5-6-minute requirements remain enforced. The supplied recording's duration and signed-out playback are unverified; the YouTube URL, team read-through and Canvas steps remain pending.

- Dec 4, E3 final verification (Shiva/Codex): confirmed both full names, UT EIDs ss237949/vg25344 and FP-Team 149 on the first page. Added a short cited, unnumbered Acknowledgments after Conclusion and before References, with build guards for identity and visible placement. All 71 tests pass. All 44 saved model/prediction pairs match their receipts and actual model inference works. Real-model Streamlit checks pass for the 200-review sample (102 retained, average 4.24 to 4.26), valid/missing-rating/invalid CSVs, empty/retain-all states and the hand-checked 3.50 to 3.33 example. Merged Ashok's latest nine-slide, one-presenter deck (#17), synchronized its 5:30 script/notes and normalized four sub-1e-12 embedded-workbook rounding literals; all other PPTX parts and the reported results are unchanged. All three native chart workbooks pass file validation and all slides were rendered/reviewed. The native PowerPoint UI check was stopped by the user; no native-app validation is claimed. The rebuilt paper remains 8 content pages plus references. Personal team review, the real video details, final video-dependent build and Canvas membership/submission remain pending.

- Dec 1, presentation correction: the user confirmed that one person will present. Removed all personal names from the deck, including the opening author block, every named footer, and narration notes. The matching 689-word script has no speaker assignments or handoffs; the ten-slide problem/solution/findings flow and planned 5:35 duration remain. Verified all presentation XML for name removal, matching narration, preserved evidence and embedded screenshot; refreshed the review ZIP. Report authorship and experiment results are unchanged.

- Dec 1, requested report/deck revision (Shiva/Codex): used both supplied example reports as structure references while retaining the unmodified NeurIPS 2026 style. The report now separates Approach, Experimental setup, Results, Analysis and discussion, and Conclusion; all original evidence tables/figures and experiment numbers are preserved. The ten-slide recording deck opens with Problem, ReviewLens solution, and Key findings, then presents supporting evidence and the demo. Updated all slide notes and both speakers' script (691 words, planned 5:35). Rebuilt and visually checked all 8 content + 1 reference pages and all ten slides; verified slide/script order, embedded screenshot, preserved tables/figures, unchanged evidence/style, and the refreshed review package. Recording, real video details and submission remain pending.

- Dec 1, user-directed technical closeout (Shiva/Codex): reran all 40 fixed errors with the full original codebook, correcting v1's omission of visible source cutoffs. V2 has 20 short-text and 4 truncation tags (3 visible cutoffs, 1 verified encoder-limit case). The supplied 20-case sheet was not a model input or matching target; authorship/independence remain unconfirmed, so the independent-human study is superseded/unperformed and no agreement is reported. Both AI runs, the original pack, blank templates and supplied workbook are preserved. Integrated aggregate provenance/counts, checked 40 numeric report claims, and confirmed classifier/simulation summaries and population diagnostics byte-identical to main. All 69 tests pass; affected annotation/delivery checks also pass after final edits. Captured and reviewed synthetic-only screenshots for all three UI tabs. Rebuilt and visually checked all pages of the official-template PDF (8 content + 1 reference) and all ten recording slides, including the embedded screenshot; the matching 741-word two-speaker script targets 5:35. The review ZIP is verified and explicitly not for submission. E4 personal team review, F1 recording/YouTube, video-dependent F2 final build, F3 final review and F4 Canvas group/submission remain; the user confirms the video is not recorded.

- Nov 30, user-requested D2 AI labeling (Shiva/Codex): all 40 primary cases have AI-assisted tags/reasons from local qwen3.5-coder:latest; exact source excerpts and deterministic word/token rules were checked. The original 100-case pack, both blank human sheets and existing published results were preserved. Committed the executed local runner and text-free aggregate counts/provenance; row-level labels, notes, model responses and workbooks stay private to protect Ashok's independent coding. No human agreement is claimed; D4's human-AI comparison and report integration remain pending.

- Nov 30, D2/D3/D4 preparation and E1/E3 draft (Shiva/Codex): froze a 40-error primary sample (two per model/category) and 20 nested overlaps before coding; documented the amendment from the older 40-shared-case protocol. Separate private workbooks have blank labels and an eight-tag guide; both were uploaded to the approved private Drive folder, with Shiva's file owner-only and Ashok a reader of his file. Added validation and agreement/report-generation commands; incomplete inputs cannot publish statistics. All 65 tests pass. Confirmed full author names, removed the MarkItDown report paragraph, updated the application description, and added AI-use disclosure. Rebuilt and visually checked the 7-content-page plus 1-reference-page draft and verified the review-only ZIP. D2/D3 human labels, observed D4 statistics, Ashok's report review, recording/upload and final submission remain pending; no human completion or agreement is claimed.

- Nov 30, B3 (Shiva/Codex): merged reviewed PR #12 (Ashok's train recipe fingerprints), then completed issue #7's comparison-cache provenance and items 2-4. Cache identity now includes code/protocol; paired macro bootstrap uses one shared category-validity mask; E3 notes show conditional error with defined/total batches and all-filtered share; reporting settings come from the protocol. All 58 tests pass, including source-mutation cache rejection, undefined-category fixtures and nondefault report/plot settings. Isolated analysis `tmp/b3_validation_v3` re-summarized 70,000 saved method/batch records (700 summaries) and recomputed the 1,000-replicate macro comparison: every existing numerical result matched exactly. All 100 guarded published/model/prediction/private-pack files remained byte-identical. No report claims or historical receipts changed; issue #7 closes with the B3 PR merge.

- Nov 29, C3 (Shiva/Codex): tested the combined C1/C2 head `504e2d2`; all 50 tests pass. The sample contains 100 OR and 100 CG reviews from the local IID test split. Valid, missing-rating and mixed-invalid CSVs, the demo example, retain-all and all-filtered states passed; the example's retained ratings [2, 5, 3] give 10/3 = 3.33. Listed the all-invalid CSV diagnostic issue on [PR #8](https://github.com/SSkumar64/reviewlens-cs388-fall2026/pull/8#issuecomment-7266540047). Live-app visual review on [PR #9](https://github.com/SSkumar64/reviewlens-cs388-fall2026/pull/9#issuecomment-7266542203) found the inspected layout good; C1/C2 remain open for the input fix and attached screenshots. No source or reported-number changes.

- Nov 29, B2/B3 triage (Shiva/Codex): B2 is complete; accepted findings and ownership are recorded on [issue #7](https://github.com/SSkumar64/reviewlens-cs388-fall2026/issues/7#issuecomment-7266543226). PR #5 did not fix the cache dependency gap. Ashok owns train recipe fingerprints; Shiva owns comparison-cache provenance, paired bootstrap validity and protocol/reporting guards. B3 remains open; update fingerprints or invalidate affected caches before changing metrics. All saved E3 summaries have zero all-filtered frequency.

- Nov 29, B4/A4 (Shiva/Codex): repository visibility verified private and Ashok's write role preserved. Uploaded the original 100-unique-case coding pack (80 errors, 20 successes) to Drive `reviewlens-shared/private/`; verified reader permission for Ashok's approved account. Local original and upload snapshot match the published pack SHA-256 `3f8ba1a17fdfec7f7cfffbf866161bdf8238c72f8577fc355835f821de0ee055`; no regenerated coding pack substituted and no review text committed.

- Nov 29, B1 (Ashok/Claude): full CPU reproduction on Python 3.14.4 with pinned deps (run `reproduction_cpu_v2`); 48 tests pass. Dataset SHA, 40,405 rows, 7,000 batches and all E3 simulation results match exactly; no model/C/threshold selection changed. Classification metrics differ by at most ~2e-6, except one TF-IDF review in the Electronics held-out fold (fn 202->201). Headline numbers are unchanged at reported precision. All artifact/prediction hashes differ because files record the run ID; the MiniLM matrix hash also differs (CPU floating point). Published results stay on `reviewlens_v1_1_cpu`. The regenerated coding pack's hash differs, so B4 is still needed.

- Nov 29, B3 validation fixes (direct user request): preserve existing coding packs, canonicalize new recipe JSON hashes, reject unsafe run IDs, include shared instructions/theme in submission ZIPs, correct B4's source path and main-branch reproduction commands, and restore local pip. All 48 tests passed; all 44 saved model/prediction pairs and the 100-case coding pack were verified unchanged. Historical model-run receipts and measured results remain unchanged. The separate B2 review and remaining human/video tasks are still open.

- Nov 29, A4 (Shiva/Codex): reviewed the setup-only diff; no deletions, private data, or secrets added. Added Codex notes and project-anchored Claude read-deny patterns. All 38 local tests and structural setup checks passed; native Codex prompt diagnostics loaded the project instructions without a model call. Claude rule syntax was checked against its official documentation; this review did not run a live Claude refusal test. No experiment code or reported numbers changed.
