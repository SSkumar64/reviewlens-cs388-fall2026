# Report, recording, and submission

The required report is in report/main.tex using the unmodified NeurIPS 2026 style. The validated page count is recorded in reports/report_build.json. It is a review draft until the team reads it and adds the real video link. The recording PowerPoint has ten slides with timed narration notes; docs/VIDEO_SCRIPT.md provides the matching script for one presenter. Personal names and speaker assignments are omitted from the deck.

The report follows the supplied examples' research structure: Introduction, Related work, Approach, Experimental setup, Results, Analysis and discussion, Conclusion, then References. Their older visual format does not replace this year's required NeurIPS template. The deck opens with the problem, the ReviewLens solution, and key findings before presenting evaluation details, error analysis and the demo.

## Current files

- output/pdf/ReviewLens_Report_DRAFT.pdf: compiled review PDF, with a visible pending-video notice.
- output/submission/ReviewLens_REVIEW_NOT_FOR_SUBMISSION.zip: reviewed PDF and allowlisted code, clearly marked as a review package.
- docs/ERROR_ANALYSIS.md and reports/error_analysis.json: reproducible diagnostics and disclosed examples.
- examples/demo_reviews.csv: four invented input rows for a short app demonstration, with no asserted fraud labels.
- docs/presentation/ReviewLens_Recording_Deck.pptx: updated offline recording copy. The earlier Spaces deck is read-only through the current connection.
- docs/screenshots/: actual local app screenshots using synthetic review text.

## Build a review copy

Install Tectonic separately and make it available on PATH. The build uses the official style without modifying margins or fonts. On first use Tectonic downloads TeX packages. The current workspace also has a bundled Python with pypdf; a clean checkout can use:

```powershell
.venv\\Scripts\\python.exe -m pip install -r requirements-report.txt
.venv\\Scripts\\python.exe scripts/build_report.py
.venv\\Scripts\\python.exe scripts/create_submission.py
```

The builder checks the unmodified style hash, six-to-eight content pages, separate references, final first-page video hyperlink when provided, and overflowing TeX boxes. Always inspect the newly compiled PDF visually after editing. The ZIP builder checks source/PDF hashes and verifies ZIP CRC and bytes. It includes PLAN.md, shared agent instructions, the Streamlit theme, and shared Claude settings; local Claude settings and Streamlit secrets remain excluded. It never includes dataset rows, downloaded weights, trained artifacts, private results, caches, or video files.

## Finish after recording

1. Read the current PDF together. The user-requested full-codebook AI analysis is integrated and explicitly disclosed. The original independent-human study was not performed; authorship and independence of the supplied 20-case sheet are unconfirmed, so no human agreement is reported. Author names are confirmed as Shiva Kumar Sriramulugari and Venkata Ashok Kumar Gorantla. Only the video link remains a visible report placeholder.
2. Record and upload an **Unlisted** 5–6-minute YouTube video using VIDEO_SCRIPT.md. Play the link signed out and record the actual duration in seconds.
3. Supply the real URL and confirmed details to the final builder. This example deliberately uses placeholder text and cannot pass validation as written:

```powershell
.venv\\Scripts\\python.exe scripts/build_report.py --final --shiva-name "Shiva Kumar Sriramulugari" --ashok-name "Venkata Ashok Kumar Gorantla" --video-url "YOUR REAL YOUTUBE WATCH URL" --video-duration-seconds 335 --confirm-video-unlisted
.venv\\Scripts\\python.exe scripts/create_submission.py --final
```

Replace 335 with your measured duration. The confirmation flag records the team's assertion that the video is unlisted and playable; the script does not remotely verify that assertion. A real URL alone cannot prove recording content or privacy status. Re-render/review the final PDF and verify the first-page link. Output: output/pdf/ReviewLens_Report.pdf and output/submission/ReviewLens_Submission.zip.

4. Both join the same empty FP-Team-## Project Group on Canvas People. One teammate submits the final ZIP to **Final Project Report: Team Project** by **December 4, 2026, 11:59 pm Central**. Do not upload the video to Canvas. Check the submission receipt and downloaded ZIP.

The user confirmed that the video is not recorded yet. No Canvas submission, group membership, recording, YouTube upload, independent two-coder study, or personal signoff is claimed by these scripts. Final PDF/ZIP creation intentionally waits for the real video details.

## Scope of the optional roadmap

The core research/application and delivery preparation are complete. The project plan's optional extensions remain separate studies: character/ensemble baselines, calibration, validity-audited typo tests, newer-generator data, and new industries. They are not required by the supplied handout and are not reported as completed. Modern-generator and restaurant/doctor/hospital claims need appropriately characterized new data. MarkItDown service integrations also require their specific configured credentials/services. The capability matrix records the distinction between installed support and exercised capability.
