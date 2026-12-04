"""Compile the unmodified NeurIPS template and validate course page/link rules."""
import argparse,hashlib,json,re,shutil,subprocess
from pathlib import Path
from urllib.parse import urlsplit,parse_qs
ROOT=Path(__file__).resolve().parents[1]
STYLE_SHA256="c3fc2894e83d2517ca18b66741d6c595986d97957dc08ec08bb2125a7ec4555a"
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def latex_text(value):
    replacements={"\\":r"\textbackslash{}","{":r"\{","}":r"\}","$":r"\$","&":r"\&","#":r"\#","%":r"\%","_":r"\_","~":r"\textasciitilde{}","^":r"\textasciicircum{}"}
    return "".join(replacements.get(c,c) for c in value.replace("\n"," ").replace("\r"," "))
def youtube_url(value):
    u=urlsplit(value.strip())
    if u.scheme!="https" or u.username or u.password or u.port not in (None,443):
        raise ValueError("Use an HTTPS YouTube watch/share URL.")
    if u.hostname in {"www.youtube.com","youtube.com","m.youtube.com"} and u.path=="/watch":
        ids=parse_qs(u.query).get("v",[])
        video_id=ids[0] if len(ids)==1 else ""
    elif u.hostname=="youtu.be":
        video_id=u.path.lstrip("/")
    else:raise ValueError("Use youtube.com/watch?v=... or youtu.be/....")
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}",video_id):
        raise ValueError("YouTube video ID must have eleven valid characters.")
    return "https://www.youtube.com/watch?v="+video_id
def recording_url(value,*,final=False,allow_google_vids_final=False):
    value=value.strip()
    # Final Google Vids files require an explicit exception, recorded in the
    # receipt and ZIP. This does not satisfy the handout's YouTube requirement.
    if (not final or allow_google_vids_final) and re.fullmatch(r"https://docs\.google\.com/videos/(?:u/\d+/)?d/[A-Za-z0-9_-]+/(?:play|edit)(?:\?usp=[A-Za-z0-9_-]+)?",value):
        return value
    return youtube_url(value)
def validate_final(args):
    google_exception=getattr(args,"allow_google_vids_final",False)
    if google_exception and not args.final:
        raise ValueError("The Google Vids final-file exception requires --final.")
    if not args.final:return
    if not (args.shiva_name and args.ashok_name and args.video_url):
        raise ValueError("Final files need both author names and the supplied video URL.")
    if google_exception:
        url=recording_url(args.video_url,final=True,allow_google_vids_final=True)
        if urlsplit(url).hostname!="docs.google.com":
            raise ValueError("This exception applies only to a Google Vids recording.")
        if args.confirm_video_unlisted:
            raise ValueError("A Google Vids recording cannot be confirmed as an unlisted YouTube video.")
        if not getattr(args,"confirm_video_playback",False):
            raise ValueError("Final Google Vids files need team-confirmed signed-out playback.")
        if args.video_duration_seconds is None or not 300<=args.video_duration_seconds<=360:
            raise ValueError("Final video duration must be between 300 and 360 seconds.")
        return
    if not args.confirm_video_unlisted:
        raise ValueError("Final build needs both author names, real video URL, and explicit unlisted/playback confirmation.")
    if args.video_duration_seconds is None or not 300<=args.video_duration_seconds<=360:
        raise ValueError("Final video duration must be between 300 and 360 seconds.")
def validate_identity(first_page,author_names,project_team,shiva_eid,ashok_eid):
    text=" ".join(first_page.split())
    fields=[("author",name) for name in author_names]+[("project team",project_team),("Shiva UT EID",shiva_eid),("Ashok UT EID",ashok_eid)]
    for label,value in fields:
        expected=" ".join(value.split())
        if not expected or expected not in text:
            raise ValueError(f"Required {label} is missing from the PDF first page: {value}")

def validate_acknowledgments(source,pdf_text):
    heading=r"\section*{Acknowledgments}"
    if heading not in source or r"\begin{ack}" in source:
        raise ValueError("Use a visible unnumbered Acknowledgments section, not the ack environment.")
    if not source.index(r"\section{Conclusion}")<source.index(heading)<source.index(r"\bibliography{"):
        raise ValueError("Acknowledgments must follow Conclusion and precede References.")
    conclusion=re.search(r"\bConclusion\b",pdf_text)
    acknowledgments=re.search(r"\bAcknowledgments\b",pdf_text)
    references=re.search(r"(?:^|\n)\s*References\b",pdf_text)
    if not all([conclusion,acknowledgments,references]) or not conclusion.start()<acknowledgments.start()<references.start():
        raise ValueError("The compiled PDF must show Acknowledgments between Conclusion and References.")

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--final",action="store_true")
    p.add_argument("--allow-google-vids-final",action="store_true",help="Finalize files with a supplied Google Vids link, confirmed duration/playback, and a recorded exception to the YouTube requirement.")
    p.add_argument("--shiva-name",default="Shiva Kumar Sriramulugari")
    p.add_argument("--ashok-name",default="Venkata Ashok Kumar Gorantla");p.add_argument("--video-url")
    p.add_argument("--team-name",default="FP-Team 149")
    p.add_argument("--shiva-eid",default="ss237949")
    p.add_argument("--ashok-eid",default="vg25344")
    p.add_argument("--video-duration-seconds",type=float)
    p.add_argument("--confirm-video-unlisted",action="store_true",help="Team confirms Unlisted, signed-out playback, and recorded duration.")
    p.add_argument("--confirm-video-playback",action="store_true",help="Team reports that the supplied recording plays without signing in; does not assert YouTube hosting or duration.")
    args=p.parse_args()
    validate_final(args)
    url=recording_url(args.video_url,final=args.final,allow_google_vids_final=args.allow_google_vids_final) if args.video_url else None
    google_vids=bool(url and urlsplit(url).hostname=="docs.google.com")
    report=ROOT/"report";build=report/"build";build.mkdir(parents=True,exist_ok=True)
    if sha(report/"neurips_2026.sty")!=STYLE_SHA256:
        raise ValueError("Official stylesheet bytes changed. Restore the supplied unmodified style.")
    video=r"\textbf{Review draft: video link pending team recording and upload.}"
    if url:
        video=r"Video: \href{"+url+"}{Watch the presentation"+(" (Google Vids)" if google_vids else "")+"}"
        if google_vids and not args.final:video+=r"\\\textit{Review copy: unlisted YouTube link pending.}"
    metadata=(r"\newcommand{\ShivaName}{"+latex_text(args.shiva_name or "Shiva")+"}\n"+
        r"\newcommand{\AshokName}{"+latex_text(args.ashok_name or "Ashok")+"}\n"+
        r"\newcommand{\ProjectTeam}{"+latex_text(args.team_name)+"}\n"+
        r"\newcommand{\ShivaEID}{"+latex_text(args.shiva_eid)+"}\n"+
        r"\newcommand{\AshokEID}{"+latex_text(args.ashok_eid)+"}\n"+
        r"\newcommand{\VideoLine}{"+video+"}\n")
    (report/"metadata.tex").write_text(metadata,encoding="utf-8",newline="\n")
    executable=shutil.which("tectonic")
    if not executable:raise RuntimeError("Install Tectonic or compile report/main.tex in a LaTeX environment.")
    subprocess.run([executable,"--outdir","build","--keep-logs","--keep-intermediates","main.tex"],cwd=report,check=True)
    from pypdf import PdfReader
    pdf=build/"main.pdf";reader=PdfReader(pdf)
    aux=(build/"main.aux").read_text(encoding="utf-8")
    match=re.search(r"\\newlabel\{LastContentPage\}\{\{[^}]*\}\{(\d+)\}",aux)
    if not match:raise ValueError("Missing content-page marker.")
    content_pages=int(match.group(1))
    refs=[i+1 for i,page in enumerate(reader.pages) if re.match(r"^\s*References\b",page.extract_text())]
    if not 6<=content_pages<=8 or refs!=[content_pages+1]:
        raise ValueError(f"Course page rules failed: content={content_pages}, references={refs}.")
    first=reader.pages[0].extract_text(extraction_mode="layout")
    validate_identity(first,[args.shiva_name,args.ashok_name],args.team_name,args.shiva_eid,args.ashok_eid)
    validate_acknowledgments((report/"main.tex").read_text(encoding="utf-8"),"\n".join(page.extract_text() for page in reader.pages))
    if args.final and any(notice in first for notice in ["Review draft","Review copy","video link pending"]):
        raise ValueError("Final PDF still contains a draft notice.")
    if url:
        uris=[a.get_object().get("/A",{}).get("/URI") for a in reader.pages[0].get("/Annots",[])]
        if url not in uris:raise ValueError("Video hyperlink is missing from the first page.")
    if "Overfull" in (build/"main.log").read_text(encoding="utf-8",errors="replace"):
        raise ValueError("Report has overflowing TeX boxes. Inspect and fix before delivery.")
    destination=ROOT/"output/pdf"/("ReviewLens_Report.pdf" if args.final else "ReviewLens_Report_DRAFT.pdf")
    destination.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(pdf,destination)
    source_paths=["report/main.tex","report/metadata.tex","report/human_analysis.tex","report/references.bib","report/neurips_2026.sty",
        "reports/figures/category_transfer.png","reports/figures/rating_simulation.png",
        "reports/results_summary.json","reports/error_analysis.json","reports/ai_assisted_coding.json"]
    receipt={"final":args.final,"pdf":destination.relative_to(ROOT).as_posix(),"pdf_sha256":sha(destination),
        "authors":[args.shiva_name,args.ashok_name],"project_team":args.team_name,"shiva_ut_eid":args.shiva_eid,"ashok_ut_eid":args.ashok_eid,
        "content_pages":content_pages,"reference_pages":len(reader.pages)-content_pages,
        "sources_sha256":{x:sha(ROOT/x) for x in source_paths},"style_sha256":STYLE_SHA256,
        "video_url":url,"video_duration_seconds":args.video_duration_seconds,
        "team_confirmed_unlisted_and_playback":args.confirm_video_unlisted,
        "team_confirmed_playback":args.confirm_video_playback or args.confirm_video_unlisted,
        "google_vids_final_exception":args.allow_google_vids_final,
        "course_video_requirements_confirmed":bool(args.final and not google_vids and args.confirm_video_unlisted and args.video_duration_seconds is not None),
        "video_verification":"User-supplied assertions only; builder does not remotely verify visibility, content, or duration.",
        "visual_review":"Re-render and inspect the current PDF after changes; compilation is not visual proof."}
    (ROOT/"reports/report_build.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8",newline="\n")
    print(json.dumps(receipt,indent=2))
if __name__=="__main__":main()
