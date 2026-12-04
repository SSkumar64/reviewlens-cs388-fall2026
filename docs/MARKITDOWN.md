# Microsoft MarkItDown: full capability plan

Upstream: https://github.com/microsoft/markitdown . Installed version: 0.1.9. The environment requests markitdown[all], the upstream aggregate optional dependency set. requirements-tools-lock.txt records the actual resolved environment.

## Role in ReviewLens

Convert course documents and research materials to searchable Markdown, preserving a source/converter/output hash manifest. Use structured CSV parsing for model data. MarkItDown does not detect fraudulent reviews.

## Capability matrix

| Format/capability | Intended use | Requirements / verification boundary |
|---|---|---|
| PDF | Handout and papers | PDF extras; local handout conversion is the primary verification. |
| DOCX | Team notes | DOCX extras; validate a representative file before relying on extraction. |
| PPTX | Presentation/source notes | PPTX extras; extraction is not slide rendering or slide creation. |
| XLSX/XLS | Annotated tables | Spreadsheet extras; confirm schemas and formulas before analysis. |
| HTML | Saved research pages | Built-in converter; local file wrapper avoids implicit URL fetching. |
| CSV/JSON/XML/text | Reference material | Built-ins; keep structured review data in the CSV pipeline. |
| ZIP | Bundled supporting documents | Built-in archive conversion; inspect trusted local archives and output coverage. |
| EPUB | Reference books | Built-in conversion; use material you are authorized to process. |
| Images / EXIF | Image metadata and optional descriptions | Metadata may need ExifTool; rich descriptions need a separately configured LLM client. |
| Audio metadata/transcription | Supporting audio | Audio extras and possible FFmpeg; transcription can use an external service. |
| Outlook MSG | Supporting messages/files | Outlook extras; manually confirm recovered fields. |
| YouTube transcripts | Notes from an authorized source video | Transcript extras plus network and available captions; this does not upload the project video. |
| Azure Document Intelligence | Higher-quality document extraction | Optional service; requires credentials, endpoint, and separately authorized usage/cost. |
| Azure Content Understanding | Richer multimodal extraction | Optional service and runtime configuration; confirm installed-version API before integration. |
| Third-party plugins / OCR | Additional formats or image-text extraction | Separate opt-in installation and review; plugins disabled in the supplied wrapper. |
| MCP integration | Optional agent-facing converter | Separate upstream component; not required by the local preparation workflow. |

Installing all the optional dependencies does not configure every external service or test every format. Track the smoke checks we actually ran in reports/preparation_status.json. We bundle no credentials and enable no cloud endpoint behind your back, and the core research plan makes no service calls.

## Usage

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-tools.txt
.venv\Scripts\python.exe scripts/convert_materials.py "CS388_Final_Project_Fall2026 (1).pdf" --output docs/source/course_handout.md
```

The wrapper uses MarkItDown(enable_plugins=False).convert_local(...). It accepts local files, checks that the output differs from the source, writes UTF-8 Markdown, and records SHA-256/version metadata.

The installed upstream CLI can also be used for configured capabilities. Before enabling cloud, LLM, speech, or transcript services, confirm the intended data and account configuration. Installing extras does not provide credentials or service credits.

## Acceptance criteria for additional formats

Ashok owns X07: choose a small representative fixture per needed format; convert it; verify expected text/tables/fields; record exact package/tool versions and limitations. A successful conversion of a text PDF does not mean OCR will work on a scanned one. Keep full extracted source documents local.

## Distinction from the final deliverables

MarkItDown reads/converts documents. The final report still needs NeurIPS LaTeX and a rendered PDF, and the final video still needs recording and an unlisted YouTube upload.

## Observed handout extraction limitation

The provided PDF converts successfully, but some words lose spaces in extracted text. Critical requirements were checked against the original PDF and matched with whitespace normalization. Use the concise course-requirements summary for planning and the PDF for authoritative wording.

## Verified dependency combination

DOCX conversion initially failed because XML namespaces were lost during preprocessing with the initial dependency set. The locally passing combination pins lxml 6.0.2 and BeautifulSoup 4.13.5 alongside MarkItDown 0.1.9. The final verification passed PDF, CSV, DOCX, HTML, JSON, PPTX, TXT, XLSX, XML, and ZIP checks. Additional formats and service-backed capabilities remain separately listed as untested in the preparation status. These are smoke checks on small fixtures. They don't test format fidelity thoroughly.
