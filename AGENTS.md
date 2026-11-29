# ReviewLens agent instructions (Codex and Claude Code)

CS388 final project. Detect generated vs original Amazon reviews across categories and measure how filtering changes average ratings. Deadline Fri Dec 4, 2026, 11:59 pm Central. Team: Shiva (Codex) and Ashok (Claude Code).

## State
Pipeline, experiments (E1, E2 leave-one-category-out, E3 simulation), Streamlit demo, tests/CI and a report draft are DONE (run `reviewlens_v1_1_cpu`). Remaining work and task IDs live in `PLAN.md`. Do only the task you were given; do not rebuild what works.

## Read these, nothing else by default
- `PLAN.md`: remaining tasks (find your task ID, read only that section)
- `README.md`: setup and commands
- `docs/MEASURED_RESULTS.md`: headline numbers; machine-readable: `reports/results_summary.json`
- `docs/SUBMISSION.md`: report build, ZIP, Canvas steps
- `docs/DATA_CARD.md`: dataset facts and label limits
Other files in `docs/` and `reports/*.json` are history. Open one only when your task names it.

## Never open (huge or private; burns context)
`data/`, `models/`, `outputs/`, `output/`, `reports/runs/`, `reports/private/`, `reports/evaluation_results.json` (2.4 MB), `reports/simulation_results.json` (0.46 MB), `.venv/`. Never paste bulk review text into chat; use scripts or local Ollama.

## Code map (`src/reviewlens/`)
- `data.py` validate rows, dedupe provenance · `duplicates.py` near-duplicate families · `splits.py` IID + held-category splits · `prepare.py` CLI for data prep
- `models.py` M0-M3 wrappers (CG probability orientation) · `embeddings.py` pinned MiniLM cache · `train.py` fit/select/predict CLI
- `predictions.py` prediction-contract checks · `metrics.py` metrics, thresholds, bootstrap · `evaluate.py` evaluation CLI
- `simulation.py` batches and filter controls · `simulate.py` E3 CLI · `results.py` result notes/figures · `plots.py` figures · `io.py` deterministic I/O
- `demo.py` Streamlit UI · `demo_logic.py` tested UI math (keep its behavior stable)
- `scripts/`: `download_dataset.py`, `profile_dataset.py`, `analyze_errors.py`, `build_report.py`, `create_submission.py`. Report source: `report/main.tex`.

## Commands (Windows; use `.venv/bin/python` on macOS/Linux)
- Tests: `.venv\Scripts\python.exe -m unittest discover -s tests -v`
- Demo: `.venv\Scripts\python.exe -m streamlit run src/reviewlens/demo.py`
- Full reproduction: see README "Reproduce". Run long jobs (train, simulate, report build) in a terminal and read only the printed summary.

## Rules
1. One task per session. Branch `<shiva|ashok>/<task-id>`; commit as `<ID>: <summary>`; never push to `main`.
2. Every PR keeps CI green. Flag any change to a reported number so the report gets updated (Phase E).
3. Reviews read only the diff (`gh pr diff <n>` or `git diff main...origin/<branch>`).
4. Numbers in prose come from `reports/results_summary.json` or `docs/MEASURED_RESULTS.md`, never invented.
5. Wording: "generated-review score", "estimated filtered average"; labels are benchmark source labels, not proof of fraud.
6. No new status JSONs or docs unless a deliverable needs one. No new dependencies without both teammates agreeing.
7. If the plan doesn't answer a question, stop and ask your human.
8. Keep output short: summaries of 10-15 lines, PR descriptions of 10 lines or fewer.

## Codex notes
- Prefer low/medium effort for routine tasks and high for reviews when available; respect the user-selected model and settings.
- This file guides Codex; it is not a filesystem deny policy. Claude settings do not configure Codex. Do not change user/global agent settings.
- Approved scripts may process local inputs; capture summary output only. Never use shell tools to expose the never-open contents in chat.
- Start from the repository root. After instruction changes, start a new session; diagnostic prompt output must be captured and summarized, never pasted in full.
