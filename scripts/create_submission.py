"""Create an allowlisted PDF/code ZIP; final mode requires a complete report receipt."""
import argparse,hashlib,json,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DIRECTORIES=("src","tests","scripts","configs","docs","reports","examples","report",".github")
EXTENSIONS={".py",".md",".json",".txt",".toml",".yml",".yaml",".tex",".bib",".sty",".png",".jpg",".svg",".pptx"}
ROOT_FILES={"README.md","CONTRIBUTING.md","THIRD_PARTY_NOTICES.md","PLAN.md","AGENTS.md",
            "CLAUDE.md","pyproject.toml",".gitignore",".gitattributes"}
SHARED_CONFIG_FILES=(".streamlit/config.toml",".claude/settings.json")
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
def validate_receipt(root,receipt,final):
    if final and not receipt.get("final"):raise ValueError("Build a final report with the real video URL before final packaging.")
    if final and receipt.get("google_vids_final_exception"):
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
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--final",action="store_true");args=p.parse_args()
    receipt=json.loads((ROOT/"reports/report_build.json").read_text(encoding="utf-8"))
    pdf=validate_receipt(ROOT,receipt,args.final)
    entries={"ReviewLens_Report.pdf" if args.final else "ReviewLens_Report_DRAFT.pdf":pdf.read_bytes()}
    for path in source_files(ROOT):
        if path.is_symlink():raise ValueError("Refusing symlink.")
        entries["code/"+path.relative_to(ROOT).as_posix()]=path.read_bytes()
    google_exception=bool(args.final and receipt.get("google_vids_final_exception"))
    state="FINAL BUILD: team must still review, join an FP-Team group, and submit once." if args.final else "REVIEW ONLY: NOT FOR CANVAS SUBMISSION. Supply the required unlisted YouTube URL and confirmed 5-6-minute duration/playback, then rebuild with --final. Author names are confirmed."
    if google_exception:
        duration=receipt.get("video_duration_seconds")
        duration_note=f"Team-supplied duration: {duration} seconds."
        state="FINAL FILES WITH VIDEO HOSTING EXCEPTION: finalized at the user's request with the supplied Google Vids recording. The handout requires an unlisted YouTube link; that requirement is not met by Google Vids. "+duration_note+" Playback is a team assertion only. Team review and Canvas submission remain external steps."
    entries["README_FIRST.txt"]=(state+"\n\nReport: 6-8 content pages plus references, official NeurIPS 2026 format.\nCode/reproduction: code/README.md and code/docs/SUBMISSION.md.\nNo dataset, downloaded weights, trained models, private predictions, cache, or video file is included.\nCanvas: Final Project Report: Team Project, one teammate submits for the joined group.\nDeadline: December 4, 2026, 11:59 pm America/Chicago.\n").encode()
    try:commit=subprocess.check_output(["git","rev-parse","HEAD"],cwd=ROOT,text=True,stderr=subprocess.DEVNULL).strip()
    except (OSError,subprocess.CalledProcessError):commit="unavailable"
    status="final_with_video_host_exception" if google_exception else "final" if args.final else "review_only_not_for_submission"
    manifest={"status":status,"base_git_commit":commit,
        "git_note":"File hashes below are authoritative; working tree can contain newer deliverable changes.",
        "files":{name:{"sha256":sha_bytes(data),"bytes":len(data)} for name,data in sorted(entries.items())},
        "report_receipt":receipt}
    entries["PACKAGE_MANIFEST.json"]=(json.dumps(manifest,indent=2)+"\n").encode()
    dest=ROOT/"output/submission"/("ReviewLens_Submission.zip" if args.final else "ReviewLens_REVIEW_NOT_FOR_SUBMISSION.zip")
    dest.parent.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(dest,"w",compression=zipfile.ZIP_DEFLATED) as archive:
        for name,data in sorted(entries.items()):
            z=zipfile.ZipInfo(name,date_time=(2026,11,27,0,0,0));z.compress_type=zipfile.ZIP_DEFLATED
            archive.writestr(z,data)
    with zipfile.ZipFile(dest) as archive:
        if archive.testzip():raise ValueError("ZIP integrity failed.")
        if set(archive.namelist())!=set(entries):raise ValueError("ZIP population mismatch.")
        for name,data in entries.items():
            if archive.read(name)!=data:raise ValueError("ZIP member differs from source.")
    summary={"path":dest.relative_to(ROOT).as_posix(),"sha256":sha_bytes(dest.read_bytes()),"bytes":dest.stat().st_size,
        "files":len(entries),"status":manifest["status"],"zip_crc_and_contents_verified":True}
    (ROOT/"reports/package_verification.json").write_text(json.dumps(summary,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
