# Report, recording, and submission

The current report is Ashok's supplied PDF: nine content pages plus one reference page. It is packaged unchanged at the user's request. The LaTeX source and reports/report_build.json describe an earlier version and are not certified as matching this PDF. The clean archive records the actual PDF hash/pages and `source_build_verified: false`; it does not claim the six-to-eight-page limit is met. The user's Google Vids link remains on page one, with a user-confirmed 300-second duration/playback and no separate YouTube upload requested. The latest presentation has nine slides and identifies FP-Team 149 and both UT EIDs.

The clean software distribution has the research and application code with its tests and configuration, the acquisition and analysis scripts, aggregate result files, figures and standalone setup instructions. It keeps the records of scientific method and provenance and the pinned dependencies and models. It leaves out project repository links, commit identifiers, agent and task notes, source-control workflow files and document-authoring tools.

## Current files

- output/pdf/ReviewLens_Report.pdf: latest supplied PDF with the Google Vids hyperlink; nine content pages plus references.
- output/submission/ReviewLens_Submission.zip: supplied PDF plus the clean code distribution.
- output/submission/ReviewLens_Code.zip: the same standalone code without the report PDF.
- docs/ERROR_ANALYSIS.md and reports/error_analysis.json: reproducible diagnostics and disclosed examples.
- examples/demo_reviews.csv: four invented input rows for a short app demonstration, with no asserted fraud labels.
- docs/presentation/ReviewLens_Recording_Deck.pptx: latest merged presentation, delivered separately from the code archives.
- docs/screenshots/: actual local app screenshots using synthetic review text.

## Rebuild the requested final files

```powershell
.venv\\Scripts\\python.exe -m pip install -r requirements-report.txt
.venv\\Scripts\\python.exe scripts/create_submission.py --final --clean-code --supplied-report output/pdf/ReviewLens_Report.pdf
```

The supplied-PDF option inspects the actual file instead of reusing the earlier source-build receipt. Both archives contain file-level SHA-256 manifests, with no project revision identifier. The standard receipt-checked packaging mode still rejects an altered PDF, and nothing bypasses that check silently. Do not run the earlier LaTeX builder over the supplied PDF unless intentionally rebuilding that older source version.

## Verification

Follow code/README.md inside the extracted distribution (authored in docs/PACKAGE_README.md) for setup, reproduction, tests and the demo. The clean export was compiled and all 63 shipped tests passed from a fresh extracted copy, with imports verified to use that copy. Archive CRC, member hashes, unchanged runtime source/configuration and equality of the code in both archives are checked. Dataset rows, downloaded weights, trained artifacts, private predictions, caches, credentials and video files are excluded. The old report source and build receipt are left out, since they do not reproduce the supplied PDF.

## Remaining course submission steps

1. Read the supplied PDF together and verify its content, citations and required presentation format. The confirmed report identity is FP-Team 149: Shiva Kumar Sriramulugari (ss237949) and Venkata Ashok Kumar Gorantla (vg25344). Packaging does not certify the report's content, authorship, disclosure or compliance with the page limit.
2. Check the final PDF's first-page Google Vids link and the ZIP. Recording delivery is complete under the user's stated hosting choice; no separate YouTube upload is pending. The builder records user assertions and does not remotely verify the recording's contents, duration or access.
3. On Canvas People, confirm both teammates belong to the user's designated **FP-Team 149** Project Group; membership has not been verified here. One teammate submits the final ZIP to **Final Project Report: Team Project** by **December 4, 2026, 11:59 pm Central**. Do not upload the video to Canvas. Check the submission receipt and downloaded ZIP.

The user supplied the Google Vids recording, confirmed five minutes and playback, and clarified that YouTube hosting is not needed. No Canvas submission, group membership, independent two-coder study, or personal signoff is claimed by these scripts.

## Scope of the optional roadmap

The core research, the application and the delivery preparation are done. The project plan's optional extensions remain separate studies: character/ensemble baselines, calibration, validity-audited typo tests, newer-generator data, and new industries. The supplied handout does not require them, and we don't report them as done. Modern-generator and restaurant/doctor/hospital claims need appropriately characterized new data. MarkItDown service integrations also require their specific configured credentials/services. The capability matrix shows which features are only installed and which were actually exercised.
