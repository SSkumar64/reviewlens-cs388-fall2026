# Team collaboration

Shiva owns data/splits/metrics/simulation. Ashok owns models/embeddings/training/demo. Both review shared contracts and share analysis/report/video. Review the named assignments in docs/TASKS.md.

## Branch workflow

```powershell
git clone https://github.com/SSkumar64/reviewlens-cs388-fall2026.git
cd reviewlens-cs388-fall2026
git switch -c data/a01-ingestion
```

Ashok can start models/b02-baselines. Use a branch per task and task IDs in commits/PRs. Keep interface/config changes agreed and small. Avoid simultaneous edits to the same report section.

## Handoff

State task ID, behavior, limitations, exact reproduction command, data/config hashes, and commit. Include checks protecting research correctness and real supporting artifacts. Update task status only after verification. Review each other's work before merging.

Do not commit downloaded reviews, course PDFs, credentials, model caches, row-level outputs, or private excerpts. Aggregate facts and original code/documentation may be shared.

## Access

This repository is public as requested, so your friend can read and clone it. The owner can add their GitHub account through Settings > Collaborators for write access. No invitations are sent automatically.

Canvas still requires a PDF/code ZIP; the GitHub URL alone is not the submission.
