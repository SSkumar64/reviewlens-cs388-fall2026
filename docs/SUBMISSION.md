# Report, recording, and submission

The required report is in report/main.tex using the unmodified NeurIPS 2026 style. The validated page count is recorded in reports/report_build.json. The user's final Google Vids link is near the top of page one; the GitHub URL and draft labels are removed. The user confirmed a five-minute (300-second) recording and signed-out playback; these are team assertions, not remote verification. Per the user's December 4 clarification, no separate YouTube upload is required for this delivery. Ashok's latest recording PowerPoint (PR #17) has nine slides with matching narration notes; docs/VIDEO_SCRIPT.md provides the approximately 5:30 rehearsal script for one presenter. The cover identifies FP-Team 149, Shiva (ss237949), and Ashok (vg25344); there are no speaker assignments. Slide 8 uses an app screenshot, so the recording does not require a live demo.

The report follows the supplied examples' research structure: Introduction, Related work, Approach, Experimental setup, Results, Analysis and discussion, Conclusion, Acknowledgments, then References. Their older visual format does not replace this year's required NeurIPS template. The deck opens with the project question and problem, then the ReviewLens solution, evaluation and findings. The visible unnumbered Acknowledgments names and cites the AI tools and briefly describes their assistance.

## Current files

- output/pdf/ReviewLens_Report.pdf: final PDF with the supplied Google Vids hyperlink; eight content pages plus references.
- output/submission/ReviewLens_Submission.zip: final PDF and allowlisted code, with Google Vids recorded as the final video host.
- docs/ERROR_ANALYSIS.md and reports/error_analysis.json: reproducible diagnostics and disclosed examples.
- examples/demo_reviews.csv: four invented input rows for a short app demonstration, with no asserted fraud labels.
- docs/presentation/ReviewLens_Recording_Deck.pptx: final offline recording copy. The live exporter failed during the latest edit, so the validated PowerPoint is the current deliverable.
- docs/screenshots/: actual local app screenshots using synthetic review text.

## Rebuild the requested final files

```powershell
.venv\\Scripts\\python.exe scripts/build_report.py --final --confirm-video-playback --video-duration-seconds 300 --video-url "https://docs.google.com/videos/u/0/d/178w40aLuoTuGLDvxoenltpkrGaYkG6XKi-SfssjuTzE/play?usp=chrome_extension_sharing"
.venv\\Scripts\\python.exe scripts/create_submission.py --final
```

Google Vids is supported directly as the user's specified final host. Duration and signed-out playback remain mandatory team assertions. The receipt records `video_platform: google_vids` and `video_details_team_confirmed: true`; it does not describe the recording as an unlisted YouTube video. The ZIP has status `final`. The earlier review PDF/ZIP remain as historical copies.

## Build a review copy

Install Tectonic separately and make it available on PATH. The build uses the official style without modifying margins or fonts. On first use Tectonic downloads TeX packages. The current workspace also has a bundled Python with pypdf; a clean checkout can use:

```powershell
.venv\\Scripts\\python.exe -m pip install -r requirements-report.txt
.venv\\Scripts\\python.exe scripts/build_report.py --video-url "https://docs.google.com/videos/u/0/d/178w40aLuoTuGLDvxoenltpkrGaYkG6XKi-SfssjuTzE/play?usp=chrome_extension_sharing"
.venv\\Scripts\\python.exe scripts/create_submission.py
```

The builder checks the unmodified style hash, six-to-eight content pages, separate references, first-page names/team/EIDs, visible Acknowledgments after Conclusion and before References, final first-page video hyperlink when provided, and overflowing TeX boxes. Always inspect the newly compiled PDF visually after editing. The ZIP builder checks source/PDF hashes and verifies ZIP CRC and bytes. It includes PLAN.md, shared agent instructions, the Streamlit theme, and shared Claude settings; local Claude settings and Streamlit secrets remain excluded. It never includes dataset rows, downloaded weights, trained artifacts, private results, caches, or video files.

## Remaining course submission steps

1. Read the current PDF together and verify its content and citations. The user-requested full-codebook AI analysis is integrated and explicitly disclosed. The original independent-human study was not performed; authorship and independence of the supplied 20-case sheet are unconfirmed, so no human agreement is reported. The confirmed report identity is FP-Team 149: Shiva Kumar Sriramulugari (ss237949) and Venkata Ashok Kumar Gorantla (vg25344). The brief two-sentence Acknowledgments retains the model names, citations and substantive uses. Automated checks do not certify the team's personal authorship or compliance with the course's research-ownership policy.
2. Check the final PDF's first-page Google Vids link and the ZIP. Recording delivery is complete under the user's stated hosting choice; no separate YouTube upload is pending. The builder records user assertions and does not remotely verify the recording's contents, duration or access.
3. On Canvas People, confirm both teammates belong to the user's designated **FP-Team 149** Project Group; membership has not been verified here. One teammate submits the final ZIP to **Final Project Report: Team Project** by **December 4, 2026, 11:59 pm Central**. Do not upload the video to Canvas. Check the submission receipt and downloaded ZIP.

The user supplied the Google Vids recording, confirmed five minutes and playback, and clarified that YouTube hosting is not needed. No Canvas submission, group membership, independent two-coder study, or personal signoff is claimed by these scripts.

## Scope of the optional roadmap

The core research/application and delivery preparation are complete. The project plan's optional extensions remain separate studies: character/ensemble baselines, calibration, validity-audited typo tests, newer-generator data, and new industries. They are not required by the supplied handout and are not reported as completed. Modern-generator and restaurant/doctor/hospital claims need appropriately characterized new data. MarkItDown service integrations also require their specific configured credentials/services. The capability matrix records the distinction between installed support and exercised capability.
