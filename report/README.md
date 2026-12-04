# LaTeX source

Official NeurIPS 2026 style, preprint mode. Course requirement: 6 to 8 content pages excluding references. main.tex labels the last content page and starts references on a new page. No font or margin overrides.

Run scripts/build_report.py from the repository root after installing requirements-report.txt and Tectonic. The stylesheet is an unmodified byte-for-byte copy of the supplied official template, kept binary in Git to preserve its hash. Metadata is generated from explicit builder arguments. A default build contains a visible video-pending notice and produces a review PDF. See docs/SUBMISSION.md for finalization with the real YouTube link and author names.

Build intermediates are local under build/. Final/review PDFs are written under output/pdf/. Bibliographic claims use six primary research papers plus model/tool references. All measured figures are original project outputs.
