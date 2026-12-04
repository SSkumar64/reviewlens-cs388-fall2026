"""Build allowlisted archives from a validated report build or a supplied PDF."""
import argparse,hashlib,json,re,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DIRECTORIES=("src","tests","scripts","configs","docs","reports","examples","report",".github")
EXTENSIONS={".py",".md",".json",".txt",".toml",".yml",".yaml",".tex",".bib",".sty",".png",".jpg",".svg",".pptx"}
ROOT_FILES={"README.md","CONTRIBUTING.md","THIRD_PARTY_NOTICES.md","PLAN.md","AGENTS.md",
            "CLAUDE.md","pyproject.toml",".gitignore",".gitattributes"}
SHARED_CONFIG_FILES=(".streamlit/config.toml",".claude/settings.json")
CLEAN_DOCS=("docs/DATA_CARD.md","docs/EXPERIMENT_PROTOCOL.md","docs/MEASURED_RESULTS.md","docs/ERROR_ANALYSIS.md")
CLEAN_REPORTS=("reports/results_summary.json","reports/error_analysis.json","reports/ai_assisted_coding.json","reports/human_coding_manifest.json")
def sha_bytes(data):return hashlib.sha256(data).hexdigest()
def source_files(root):
    files=[]
    for folder in DIRECTORIES:
        for path in sorted((root/folder).rglob("*")):
            if not path.is_file():continue
            relative=path.relative_to(root)
            if relative.as_posix()=="reports/package_verification.json":continue
            if any(x in {"__pycache__","build","private","source",".venv",".cache",".git"} for x in relative.parts):continue
            if path.suffix not in EXTENSIONS and relative.as_posix()!="examples/demo_reviews.csv":continue
            if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
                raise ValueError("Refusing linked file outside the package root.")
            files.append(path)
    files.extend(x for x in root.iterdir() if x.is_file() and (x.name in ROOT_FILES or x.name.startswith("requirements-") and x.suffix in {".txt",".in"}))
    for x in [*SHARED_CONFIG_FILES,"data/README.md","data/raw/README.md","data/processed/README.md"]:
        if (root/x).is_file():files.append(root/x)
    for path in files:
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):
            raise ValueError("Refusing linked file outside the package root.")
    return sorted(set(files))

def clean_source_files(root):
    """Select the runnable research/application distribution, excluding authoring history."""
    files=[]
    for folder,suffixes in [("src",{".py"}),("tests",{".py"}),("configs",{".json"}),("scripts",{".py"}),("reports/figures",{".png"})]:
        for path in (root/folder).rglob("*"):
            if not path.is_file() or path.suffix not in suffixes:continue
            relative=path.relative_to(root).as_posix()
            if any(p in {"__pycache__","private",".cache"} for p in path.relative_to(root).parts):continue
            if relative in {"tests/test_delivery.py","scripts/build_report.py","scripts/create_submission.py"}:continue
            files.append(path)
    for relative in [*CLEAN_DOCS,*CLEAN_REPORTS,"examples/demo_reviews.csv",".streamlit/config.toml",
                     "pyproject.toml","THIRD_PARTY_NOTICES.md","LICENSE","LICENSE.txt",
                     "data/README.md","data/raw/README.md","data/processed/README.md"]:
        if (root/relative).is_file():files.append(root/relative)
    files.extend(p for p in root.iterdir() if p.is_file() and p.name.startswith("requirements-") and p.suffix in {".txt",".in"})
    for path in files:
        if path.is_symlink() or not path.resolve().is_relative_to(root.resolve()):raise ValueError("Refusing linked file outside the package root.")
    return sorted(set(files))

def project_reference_hits(entries,revisions=()):
    """Reject this project's publication/history identifiers, preserving dependency pins."""
    markers=[b"sskumar64",b"reviewlens-cs388-fall2026",b"base_git_commit",b"git_note"]
    revisions={r.lower() for r in revisions if re.fullmatch(r"[a-fA-F0-9]{7,40}",r)}
    hits=[]
    for name,data in entries.items():
        data=data.lower()
        if any(marker in data for marker in markers) or any(re.search(rb"(?<![0-9a-f])"+r.encode()+rb"(?![0-9a-f])",data) for r in revisions):
            hits.append(name)
    return sorted(hits)

def clean_entries(root):
    entries={"code/"+p.relative_to(root).as_posix():p.read_bytes() for p in clean_source_files(root)}
    readme=root/"docs/PACKAGE_README.md"
    if not readme.is_file() or readme.is_symlink() or not readme.resolve().is_relative_to(root.resolve()):raise ValueError("Missing standalone distribution README.")
    entries["code/README.md"]=readme.read_bytes()
    return entries

def project_revisions(root):
    try:
        values=subprocess.check_output(["git","rev-list","--all"],cwd=root,text=True,stderr=subprocess.DEVNULL).split()
    except (OSError,subprocess.CalledProcessError):return []
    return [part for value in values for part in (value,value[:7])]

def inspect_supplied_pdf(root,path):
    """Describe a supplied PDF without claiming it came from the older source build."""
    pdf=(root/path).resolve()
    if not pdf.is_relative_to((root/"output/pdf").resolve()) or not pdf.is_file():raise ValueError("Supplied report must exist in output/pdf.")
    from pypdf import PdfReader
    reader=PdfReader(pdf)
    if not reader.pages:raise ValueError("Supplied report is empty.")
    pages=[p.extract_text() for p in reader.pages]
    refs=[i for i,t in enumerate(pages) if re.match(r"^\s*References\b",t)]
    content=refs[0] if refs else None
    text="\n".join(pages).encode()
    if project_reference_hits({"supplied report":text},project_revisions(root)):
        raise ValueError("Supplied report contains project publication/history identifiers.")
    record={"origin":"supplied_pdf","pdf_sha256":sha_bytes(pdf.read_bytes()),"total_pages":len(pages),
            "content_pages":content,"reference_pages":len(pages)-content if content is not None else None,
            "content_page_limit_met":content is not None and 6<=content<=8,"source_build_verified":False}
    return pdf,record

def write_archive(dest,entries,status,**records):
    manifest={"status":status,"files":{name:{"sha256":sha_bytes(data),"bytes":len(data)} for name,data in sorted(entries.items())},**records}
    payload=dict(entries)
    payload["PACKAGE_MANIFEST.json"]=(json.dumps(manifest,indent=2)+"\n").encode()
    dest.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(dest,"w",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in sorted(payload.items()):
            z=zipfile.ZipInfo(name,date_time=(2026,11,27,0,0,0));z.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(z,data)
    with zipfile.ZipFile(dest) as archive:
        if archive.testzip() or set(archive.namelist())!=set(payload):raise ValueError("ZIP integrity/population failed.")
        for name,data in payload.items():
            if archive.read(name)!=data:raise ValueError("ZIP member differs from source.")
    return {"sha256":sha_bytes(dest.read_bytes()),"bytes":dest.stat().st_size,"files":len(payload),"status":status,"zip_crc_and_contents_verified":True}
def validate_receipt(root,receipt,final):
    if final and not receipt.get("final"):raise ValueError("Build a final report with the real video URL before final packaging.")
    if final and receipt.get("video_platform")=="google_vids":
        duration=receipt.get("video_duration_seconds")
        if not receipt.get("team_confirmed_playback") or duration is None or not 300<=duration<=360:
            raise ValueError("The Google Vids final-file receipt needs confirmed playback and a 300-360-second duration.")
    if not 6<=receipt.get("content_pages",0)<=8:raise ValueError("Invalid content-page count.")
    pdf=(root/receipt["pdf"]).resolve()
    if not pdf.is_relative_to((root/"output/pdf").resolve()) or not pdf.is_file():
        raise ValueError("Report PDF must exist in output/pdf.")
    if sha_bytes(pdf.read_bytes())!=receipt["pdf_sha256"]:raise ValueError("PDF changed since its validated build.")
    for relative,digest in receipt["sources_sha256"].items():
        path=(root/relative).resolve()
        if not path.is_relative_to(root.resolve()) or sha_bytes(path.read_bytes())!=digest:
            raise ValueError("Report sources changed; rebuild before packaging.")
    return pdf
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--final",action="store_true")
    p.add_argument("--clean-code",action="store_true",help="Export a standalone code distribution and an additional code-only ZIP.")
    p.add_argument("--supplied-report",type=Path,help="Package this supplied PDF unchanged; record actual pages without certifying a source build.")
    args=p.parse_args()
    if args.supplied_report:
        if not args.final:p.error("--supplied-report requires --final")
        pdf,receipt=inspect_supplied_pdf(ROOT,args.supplied_report)
    else:
        receipt=json.loads((ROOT/"reports/report_build.json").read_text(encoding="utf-8"))
        pdf=validate_receipt(ROOT,receipt,args.final)
    entries={"ReviewLens_Report.pdf" if args.final else "ReviewLens_Report_DRAFT.pdf":pdf.read_bytes()}
    if args.clean_code:entries.update(clean_entries(ROOT))
    else:
        for path in source_files(ROOT):
            if path.is_symlink():raise ValueError("Refusing symlink.")
            entries["code/"+path.relative_to(ROOT).as_posix()]=path.read_bytes()
    google_vids=bool(args.final and receipt.get("video_platform")=="google_vids")
    state="FINAL BUILD: team must still review, join an FP-Team group, and submit once." if args.final else "REVIEW ONLY: NOT FOR CANVAS SUBMISSION. Supply the recording URL and confirmed 5-6-minute duration/playback, then rebuild with --final. Author names are confirmed."
    if google_vids:
        duration=receipt.get("video_duration_seconds")
        duration_note=f"Team-supplied duration: {duration} seconds."
        state="FINAL BUILD: the supplied Google Vids recording is the user's specified final video link. No separate YouTube upload is required for this delivery. "+duration_note+" Playback is a team assertion only. Team review and Canvas submission remain external steps."
    if args.supplied_report:
        state="FINAL FILES: supplied report included unchanged. Detected content pages: "+str(receipt["content_pages"])+"; reference pages: "+str(receipt["reference_pages"])+". A matching source build is not verified."
    entries["README_FIRST.txt"]=(state+"\n\nCode setup, reproduction and tests: code/README.md.\nNo dataset, downloaded weights, trained models, private predictions, cache, or video file is included.\nCanvas: Final Project Report: Team Project, one teammate submits for the joined group.\nDeadline: December 4, 2026, 11:59 pm America/Chicago.\n").encode()
    status="final" if args.final else "review_only_not_for_submission"
    revisions=project_revisions(ROOT) if args.clean_code else []
    if args.clean_code and project_reference_hits(entries,revisions):raise ValueError("Clean distribution contains project publication/history identifiers: "+", ".join(project_reference_hits(entries,revisions)))
    dest=ROOT/"output/submission"/("ReviewLens_Submission.zip" if args.final else "ReviewLens_REVIEW_NOT_FOR_SUBMISSION.zip")
    record_key="report_artifact" if args.supplied_report else "report_receipt"
    summary={"path":dest.relative_to(ROOT).as_posix(),**write_archive(dest,entries,status,**{record_key:receipt})}
    if args.clean_code:
        code_entries={name:data for name,data in entries.items() if name.startswith("code/")}
        code_entries["README_FIRST.txt"]=b"ReviewLens code distribution. Unzip and follow code/README.md. The report PDF, datasets and trained models are not included.\n"
        code_dest=ROOT/"output/submission/ReviewLens_Code.zip"
        summary["code_archive"]={"path":code_dest.relative_to(ROOT).as_posix(),**write_archive(code_dest,code_entries,status)}
        summary["clean_code"]=True
    (ROOT/"reports/package_verification.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
