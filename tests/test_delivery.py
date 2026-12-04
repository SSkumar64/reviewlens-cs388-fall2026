"""Check the submission boundary with synthetic files; no PDF/TeX dependency."""
import argparse,importlib.util,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def module(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/"scripts"/(name+".py"))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
build=module("build_report");package=module("create_submission")
class DeliveryTests(unittest.TestCase):
    def test_video_host_and_id(self):
        self.assertEqual(build.youtube_url("https://youtu.be/Abcdef123_-?t=2"),"https://www.youtube.com/watch?v=Abcdef123_-")
        for value in ["https://youtube.com.evil.test/watch?v=Abcdef123_-","http://youtube.com/watch?v=Abcdef123_-",
                      "https://youtube.com/watch?v=short","https://youtube.com/watch?v=Abcdef123_-&v=Otherid1234",
                      "https://user@youtube.com/watch?v=Abcdef123_-"]:
            with self.subTest(value=value),self.assertRaises(ValueError):build.youtube_url(value)
    def test_final_needs_real_recording_assertions(self):
        args=argparse.Namespace(final=True,shiva_name="Shiva",ashok_name="Ashok",video_url="https://youtu.be/Abcdef123_-",
            confirm_video_unlisted=False,video_duration_seconds=335)
        with self.assertRaises(ValueError):build.validate_final(args)
        args.confirm_video_unlisted=True;args.video_duration_seconds=299
        with self.assertRaises(ValueError):build.validate_final(args)
        args.video_duration_seconds=335;build.validate_final(args)
    def test_google_vids_is_supported_for_final_delivery(self):
        url="https://docs.google.com/videos/u/0/d/Synthetic_Recording-123/play?usp=chrome_extension_sharing"
        self.assertEqual(build.recording_url(url),url)
        self.assertEqual(build.recording_url(url,final=True),url)
        self.assertEqual(build.recording_url("https://youtu.be/Abcdef123_-",final=True),"https://www.youtube.com/watch?v=Abcdef123_-")
        for bad in [url.replace("docs.google.com","docs.google.com.evil.test"),url.replace("https:","http:"),url.replace("/play","/delete"),url+"&injected={}"]:
            with self.subTest(bad=bad),self.assertRaises(ValueError):build.recording_url(bad)
            with self.subTest(final_bad=bad),self.assertRaises(ValueError):build.recording_url(bad,final=True)
    def test_google_final_requires_confirmed_playback_and_duration(self):
        args=argparse.Namespace(final=True,shiva_name="Shiva",ashok_name="Ashok",
            video_url="https://docs.google.com/videos/d/Synthetic_123/play",confirm_video_unlisted=False,confirm_video_playback=False,video_duration_seconds=None)
        with self.assertRaises(ValueError):build.validate_final(args)
        args.confirm_video_playback=True
        with self.assertRaises(ValueError):build.validate_final(args)
        args.video_duration_seconds=300;build.validate_final(args)
        args.confirm_video_unlisted=True
        with self.assertRaises(ValueError):build.validate_final(args)
        args.confirm_video_unlisted=False;args.video_duration_seconds=299
        with self.assertRaises(ValueError):build.validate_final(args)
        args.video_duration_seconds=335;build.validate_final(args)
        args.video_url="https://youtu.be/Abcdef123_-"
        with self.assertRaises(ValueError):build.validate_final(args)
        args.confirm_video_unlisted=True;build.validate_final(args)
        args.final=False;build.validate_final(args)
    def test_literal_author_text(self):
        self.assertEqual(build.latex_text("A&B_50%"),r"A\&B\_50\%")
        self.assertNotIn("\n",build.latex_text("Name\nSurname"))
    def test_pdf_identity_requires_names_team_and_eid(self):
        names=["Shiva Kumar Sriramulugari","Venkata Ashok Kumar Gorantla"]
        first="Shiva Kumar\nSriramulugari\nVenkata Ashok Kumar Gorantla\nFP-Team 149\nss237949\nvg25344"
        build.validate_identity(first,names,"FP-Team 149","ss237949","vg25344")
        for changed in [first.replace("Gorantla","Another"),first.replace("149","150"),first.replace("ss237949","ss000000"),first.replace("vg25344","vg00000")]:
            with self.subTest(changed=changed),self.assertRaises(ValueError):
                build.validate_identity(changed,names,"FP-Team 149","ss237949","vg25344")
    def test_acknowledgments_must_be_visible_and_correctly_placed(self):
        source=r"\section{Conclusion} Findings. \section*{Acknowledgments} AI tools. \bibliography{references}"
        pdf="7 Conclusion\nFindings.\nAcknowledgments\nAI tools.\nReferences\nCitations."
        build.validate_acknowledgments(source,pdf)
        for changed in [pdf.replace("Acknowledgments\nAI tools.\n",""),"Acknowledgments\n7 Conclusion\nReferences","7 Conclusion\nReferences\nAcknowledgments"]:
            with self.subTest(changed=changed),self.assertRaises(ValueError):
                build.validate_acknowledgments(source,changed)
        with self.assertRaises(ValueError):
            build.validate_acknowledgments(source.replace(r"\section*{Acknowledgments}",r"\begin{ack}"),pdf)
    def test_package_omits_downloads_and_private_text(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for name in ["src/a.py","docs/guide.md","examples/demo_reviews.csv","data/raw/reviews.csv","outputs/private.csv",
                         "reports/private/text.json","report/build/main.tex","docs/source/handout.md",".env","models/m.joblib"]:
                f=root/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text("synthetic")
            self.assertEqual({x.relative_to(root).as_posix() for x in package.source_files(root)},
                {"src/a.py","docs/guide.md","examples/demo_reviews.csv"})
    def test_packaging_requires_fresh_report(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);pdf=root/"output/pdf/report.pdf";pdf.parent.mkdir(parents=True);pdf.write_bytes(b"synthetic pdf")
            source=root/"report/main.tex";source.parent.mkdir();source.write_text("version one")
            receipt={"final":False,"content_pages":7,"pdf":"output/pdf/report.pdf","pdf_sha256":package.sha_bytes(pdf.read_bytes()),
                "sources_sha256":{"report/main.tex":package.sha_bytes(source.read_bytes())}}
            self.assertEqual(package.validate_receipt(root,receipt,False),pdf)
            with self.assertRaises(ValueError):package.validate_receipt(root,receipt,True)
            source.write_text("version two")
            with self.assertRaises(ValueError):package.validate_receipt(root,receipt,False)

    def test_zip_includes_shared_configuration_and_excludes_local_secrets(self):
        import zipfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            public=["README.md","PLAN.md","AGENTS.md","CLAUDE.md",".claude/settings.json",".streamlit/config.toml","report/main.tex"]
            private=[".claude/settings.local.json",".streamlit/secrets.toml",".env"]
            for name in [*public,*private]:
                path=root/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text("synthetic")
            pdf=root/"output/pdf/report.pdf";pdf.parent.mkdir(parents=True);pdf.write_bytes(b"synthetic pdf")
            receipt={"final":False,"content_pages":7,"pdf":"output/pdf/report.pdf",
                     "pdf_sha256":package.sha_bytes(pdf.read_bytes()),
                     "sources_sha256":{"report/main.tex":package.sha_bytes((root/"report/main.tex").read_bytes())}}
            (root/"reports").mkdir()
            (root/"reports/report_build.json").write_text(json.dumps(receipt))
            with patch.object(package,"ROOT",root),patch("sys.argv",["create_submission.py"]):
                package.main()
            with zipfile.ZipFile(root/"output/submission/ReviewLens_REVIEW_NOT_FOR_SUBMISSION.zip") as archive:
                names=set(archive.namelist())
                self.assertTrue({"code/"+name for name in public}.issubset(names))
                self.assertFalse({"code/"+name for name in private}&names)
                self.assertIsNone(archive.testzip())
    def test_final_package_records_google_vids_delivery(self):
        import zipfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);pdf=root/"output/pdf/report.pdf";pdf.parent.mkdir(parents=True);pdf.write_bytes(b"synthetic pdf")
            (root/"reports").mkdir()
            receipt={"final":True,"content_pages":8,"pdf":"output/pdf/report.pdf","pdf_sha256":package.sha_bytes(pdf.read_bytes()),
                "sources_sha256":{},"video_platform":"google_vids","video_details_team_confirmed":True,
                "video_duration_seconds":300,"team_confirmed_playback":True,"team_confirmed_unlisted_and_playback":False}
            for change in [{"video_duration_seconds":None},{"team_confirmed_playback":False}]:
                with self.subTest(change=change),self.assertRaises(ValueError):package.validate_receipt(root,dict(receipt,**change),True)
            (root/"reports/report_build.json").write_text(json.dumps(receipt))
            with patch.object(package,"ROOT",root),patch("sys.argv",["create_submission.py","--final"]):
                package.main()
            with zipfile.ZipFile(root/"output/submission/ReviewLens_Submission.zip") as archive:
                manifest=json.loads(archive.read("PACKAGE_MANIFEST.json"));note=archive.read("README_FIRST.txt").decode()
                self.assertEqual(manifest["status"],"final")
                self.assertEqual(manifest["report_receipt"]["video_platform"],"google_vids")
                self.assertFalse(manifest["report_receipt"]["team_confirmed_unlisted_and_playback"])
                self.assertEqual(manifest["report_receipt"]["video_duration_seconds"],300)
                self.assertIn("Google Vids",note);self.assertIn("300 seconds",note)
                self.assertNotIn("HOSTING EXCEPTION",note);self.assertNotIn("still requires",note)
                self.assertEqual(archive.read("ReviewLens_Report.pdf"),pdf.read_bytes())

    def test_clean_distribution_excludes_workflow_and_uses_standalone_readme(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            keep=["src/reviewlens/a.py","tests/test_models.py","scripts/download_dataset.py","configs/models.json",
                  "reports/results_summary.json","reports/figures/a.png","docs/DATA_CARD.md","examples/demo_reviews.csv",
                  ".streamlit/config.toml","pyproject.toml","requirements-test.txt","data/README.md"]
            omit=["README.md","PLAN.md","AGENTS.md","CLAUDE.md",".claude/settings.json",".github/workflows/ci.yml",
                  "tests/test_delivery.py","scripts/create_submission.py","scripts/build_report.py","report/main.tex",
                  "src/__pycache__/a.py","data/raw/private.csv","models/trained.joblib","reports/report_build.json","docs/SUBMISSION.md"]
            for name in [*keep,*omit,"docs/PACKAGE_README.md"]:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text("standalone" if name=="docs/PACKAGE_README.md" else name)
            entries=package.clean_entries(root)
            self.assertEqual(set(entries),{"code/"+p for p in keep}|{"code/README.md"})
            self.assertEqual(entries["code/README.md"],b"standalone")

    def test_project_reference_scan_preserves_dependency_pins(self):
        entries={"dependency.json":b'{"revision":"1110a243fdf4706b3f48f1d95db1a4f5529b4d41"}',
                 "dependency.md":b'https://github.com/microsoft/markitdown',
                 "own.md":b'https://github.com/SSkumar64/reviewlens-cs388-fall2026',
                 "history.txt":b'commit abcdef0',"metadata.json":b'{"base_git_commit":"abc"}'}
        self.assertEqual(package.project_reference_hits(entries,["abcdef0"]),["history.txt","metadata.json","own.md"])
        with tempfile.TemporaryDirectory() as temp:
            import zipfile
            p=Path(temp)/"code.zip";package.write_archive(p,{"code/a.py":b'pass\n'},"final")
            with zipfile.ZipFile(p) as z:
                manifest=json.loads(z.read("PACKAGE_MANIFEST.json"))
                self.assertNotIn("base_git_commit",manifest);self.assertNotIn("git_note",manifest)
                self.assertEqual(manifest["files"]["code/a.py"]["sha256"],package.sha_bytes(b'pass\n'))

    def test_supplied_pdf_is_inspected_without_claiming_a_source_build(self):
        from types import SimpleNamespace
        from unittest.mock import patch
        pages=[SimpleNamespace(extract_text=lambda:"Paper text") for _ in range(9)]+[SimpleNamespace(extract_text=lambda:"References\nSources")]
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);pdf=root/"output/pdf/supplied.pdf";pdf.parent.mkdir(parents=True);pdf.write_bytes(b"synthetic PDF")
            with patch.dict("sys.modules",{"pypdf":SimpleNamespace(PdfReader=lambda _:SimpleNamespace(pages=pages))}),patch.object(package,"project_revisions",return_value=[]):
                result,record=package.inspect_supplied_pdf(root,Path("output/pdf/supplied.pdf"))
            self.assertEqual(result,pdf.resolve());self.assertEqual(record["content_pages"],9)
            self.assertEqual(record["reference_pages"],1);self.assertFalse(record["content_page_limit_met"])
            self.assertFalse(record["source_build_verified"])
            with self.assertRaises(ValueError):package.inspect_supplied_pdf(root,Path("../outside.pdf"))

    def test_clean_full_and_code_archives_have_identical_code(self):
        import zipfile
        from unittest.mock import patch
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for name in ["docs/PACKAGE_README.md","src/reviewlens/a.py","PLAN.md"]:
                p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text("standalone")
            pdf=root/"output/pdf/supplied.pdf";pdf.parent.mkdir(parents=True);pdf.write_bytes(b"supplied")
            record={"origin":"supplied_pdf","total_pages":10,"content_pages":9,"reference_pages":1,"source_build_verified":False}
            (root/"reports").mkdir()
            with patch.object(package,"ROOT",root),patch.object(package,"inspect_supplied_pdf",return_value=(pdf,record)),patch.object(package,"project_revisions",return_value=[]),patch("sys.argv",["create_submission.py","--final","--clean-code","--supplied-report","output/pdf/supplied.pdf"]):
                package.main()
            with zipfile.ZipFile(root/"output/submission/ReviewLens_Submission.zip") as full,zipfile.ZipFile(root/"output/submission/ReviewLens_Code.zip") as code:
                a={n:full.read(n) for n in full.namelist() if n.startswith("code/")}
                b={n:code.read(n) for n in code.namelist() if n.startswith("code/")}
                self.assertEqual(a,b);self.assertNotIn("code/PLAN.md",a)
                self.assertEqual(full.read("ReviewLens_Report.pdf"),b"supplied")
                self.assertNotIn("ReviewLens_Report.pdf",code.namelist())
                self.assertEqual(json.loads(full.read("PACKAGE_MANIFEST.json"))["report_artifact"],record)

if __name__=="__main__":unittest.main()
