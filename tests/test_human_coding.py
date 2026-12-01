import csv
from contextlib import redirect_stdout
import importlib.util
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from reviewlens.human_coding import FIELDS,prepare,analyze,publish,human_latex
from reviewlens.io import sha256_file,write_json


class HumanCodingTests(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name)
        self.pack=self.root/"original.csv";self.config=self.root/"config.json"
        self.private=self.root/"private";self.manifest=self.root/"manifest.json"
        cases=[]
        for model in ["tfidf_logreg","minilm_logreg"]:
            for category in ["a","b"]:
                for _ in range(3):
                    cases.append({"case_id":f"case-{len(cases)+1:03d}","row_id":f"row-{len(cases)+1:03d}","model_id":model,"category":category,
                                  "correct":"False","y_true":"1","score_cg":"0.1","rating":"4","text":"Synthetic review fixture."})
        self.write(self.pack,cases,list(cases[0]))
        self.definition={"version":"fixture","seed":42,"source_pack_sha256":sha256_file(self.pack),
                         "errors_per_model_category":2,"overlap_per_model_category":1,
                         "expected_primary_cases":8,"expected_overlap_cases":4,"selection":"fixture",
                         "tags":{"generic_language":"generic","detailed_experience":"detailed","other_unclear":"other"}}
        write_json(self.config,self.definition)
        prepare(self.pack,self.config,self.private,self.manifest)

    def write(self,path,rows,fields=FIELDS):
        with path.open("w",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=fields);writer.writeheader();writer.writerows(rows)

    def read(self,role):
        with (self.private/(role+"_coding.csv")).open(newline="",encoding="utf-8") as stream:return list(csv.DictReader(stream))

    def complete(self):
        for role in ["shiva","ashok"]:
            rows=self.read(role)
            for index,item in enumerate(rows):
                item.update(reviewed="yes",tags="detailed_experience" if role=="ashok" and index>=2 else "generic_language")
            self.write(self.private/(role+"_coding.csv"),rows)

    def analysis(self):
        return analyze(self.pack,self.config,self.manifest,self.private/"shiva_coding.csv",self.private/"ashok_coding.csv")

    def test_assignments_are_balanced_nested_and_blank(self):
        manifest=json.loads(self.manifest.read_text())
        primary=self.read("shiva");overlap=self.read("ashok")
        self.assertEqual((len(primary),len(overlap)),(8,4))
        self.assertTrue(set(manifest["overlap_case_ids"])<set(manifest["primary_case_ids"]))
        for model in ["tfidf_logreg","minilm_logreg"]:
            for category in ["a","b"]:
                self.assertEqual(sum(item["model_id"]==model and item["category"]==category for item in primary),2)
        self.assertTrue(all(not item["reviewed"] and not item["tags"] for item in primary+overlap))
        self.assertNotIn("Synthetic review",self.manifest.read_text())

    def test_prepare_preserves_existing_coding_and_original_bytes(self):
        source=self.pack.read_bytes();self.complete()
        annotated=(self.private/"shiva_coding.csv").read_bytes()
        prepare(self.pack,self.config,self.private,self.manifest)
        self.assertEqual((self.private/"shiva_coding.csv").read_bytes(),annotated)
        self.assertEqual(self.pack.read_bytes(),source)
        rows=self.read("shiva");rows[0]["text"]="changed context";self.write(self.private/"shiva_coding.csv",rows)
        changed=(self.private/"shiva_coding.csv").read_bytes()
        with self.assertRaises(FileExistsError):prepare(self.pack,self.config,self.private,self.manifest)
        self.assertEqual((self.private/"shiva_coding.csv").read_bytes(),changed)

    def test_blank_unknown_and_duplicate_annotations_are_rejected(self):
        with self.assertRaisesRegex(ValueError,"Incomplete"):self.analysis()
        self.complete();rows=self.read("ashok");rows[0]["tags"]="invented_tag";self.write(self.private/"ashok_coding.csv",rows)
        with self.assertRaisesRegex(ValueError,"unknown tags"):self.analysis()
        self.complete();rows=self.read("ashok");rows[1]["case_id"]=rows[0]["case_id"];self.write(self.private/"ashok_coding.csv",rows)
        with self.assertRaisesRegex(ValueError,"case IDs"):self.analysis()

    def test_hand_checked_agreement_and_no_private_notes_in_output(self):
        self.complete();result=self.analysis()
        self.assertEqual(result["exact_tag_set_agreement"],{"agree":2,"total":4,"fraction":0.5})
        self.assertEqual(result["primary_tag_counts"]["generic_language"],8)
        self.assertEqual(result["per_tag_binary_agreement"]["generic_language"],0.5)
        self.assertEqual(result["per_tag_binary_agreement"]["other_unclear"],1)
        self.assertIn(r"2/4 (50.0\%)",human_latex(result))
        self.assertNotIn("text",result)
        report=self.root/"error.json";notes=self.root/"notes.md"
        write_json(report,{"existing_diagnostics":{"n":123}})
        fragment=self.root/"human.tex"
        publish(result,report,notes,fragment);publish(result,report,notes,fragment)
        self.assertIn(r"\begin{tabular}",fragment.read_text())
        self.assertEqual(json.loads(report.read_text())["existing_diagnostics"],{"n":123})
        self.assertEqual(notes.read_text().count("## Independent human coding"),1)
        self.assertNotIn("Synthetic review",notes.read_text())

    def test_modified_source_is_rejected(self):
        self.complete();self.pack.write_bytes(self.pack.read_bytes()+b"\n")
        with self.assertRaisesRegex(ValueError,"frozen original"):self.analysis()

    def test_modified_manifest_is_rejected(self):
        self.complete();manifest=json.loads(self.manifest.read_text())
        manifest["primary_case_ids"].reverse();write_json(self.manifest,manifest)
        with self.assertRaisesRegex(ValueError,"manifest"):self.analysis()

    def test_exploratory_refresh_preserves_bound_human_study(self):
        self.complete();human=self.analysis()
        source=self.root/"outputs/analysis/human_error_coding.csv"
        source.parent.mkdir(parents=True);source.write_bytes(self.pack.read_bytes())
        destination=self.root/"reports/error_analysis.json"
        hashes={"fixture.csv":"hash"}
        write_json(destination,{"prediction_sha256":hashes,"human_coding":human,"human_annotation":"team coding"})
        script_path=Path(__file__).resolve().parents[1]/"scripts/analyze_errors.py"
        spec=importlib.util.spec_from_file_location("exploratory_fixture",script_path)
        script=importlib.util.module_from_spec(spec);spec.loader.exec_module(script)
        rows=[{"row_id":"r","text":"Synthetic review.","y":1,"label":"CG","category":"a","rating":5}]
        scores={"tfidf_logreg":{"r":0.1},"minilm_logreg":{"r":0.9}}
        with patch.object(script,"ROOT",self.root),patch.object(script,"read_processed",return_value=rows),patch.object(script,"target_scores",return_value=(scores,hashes)),redirect_stdout(io.StringIO()):
            script.main()
            self.assertEqual(json.loads(destination.read_text())["human_coding"],human)
            before=destination.read_bytes();source.write_bytes(source.read_bytes()+b"\n")
            with self.assertRaisesRegex(ValueError,"different provenance"):script.main()
            self.assertEqual(destination.read_bytes(),before)


if __name__=="__main__":unittest.main()
