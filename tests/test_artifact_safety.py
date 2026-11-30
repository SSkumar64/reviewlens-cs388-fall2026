"""Regression checks for annotation preservation, recipe identity, and run namespaces."""
import copy
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from reviewlens.io import sha256_json_file,validate_run_id,write_json,write_csv
from reviewlens.results import CASE_FIELDS,make_case_pack
from reviewlens.train import recipe,train_fold

ROOT=Path(__file__).resolve().parents[1]

def coding_fixture():
    rows=[{"row_id":str(i),"category":"fixture","rating":5,"y":i%2,
           "text":"Synthetic review "+str(i)} for i in range(8)]
    scores={r["row_id"]:(1-r["y"] if int(r["row_id"])<4 else r["y"]) for r in rows}
    return rows,{"tfidf_logreg":scores,"minilm_logreg":scores.copy()}

class CasePackSafetyTests(unittest.TestCase):
    def test_existing_annotations_order_and_extra_columns_survive(self):
        rows,scores=coding_fixture()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"coding.csv"
            first=make_case_pack(rows,scores,path,42)
            self.assertFalse(first["reused_existing_pack"])
            with path.open(newline="",encoding="utf-8") as stream:items=list(csv.DictReader(stream))
            items[0].update(shiva_tags="short text",ashok_tags="mixed sentiment",reconciled_tags="other",notes="Human note, with punctuation")
            items.reverse()
            write_csv(path,items,[*CASE_FIELDS,"notes"])
            before=path.read_bytes()
            again=make_case_pack(rows,scores,path,42)
            self.assertEqual(path.read_bytes(),before)
            self.assertTrue(again["reused_existing_pack"])
            self.assertEqual(again["annotation_counts"],{"shiva_tags":1,"ashok_tags":1,"reconciled_tags":1})
            self.assertNotIn("unannotated",again["coding_status"])
            self.assertEqual(again["private_file_sha256"],hashlib.sha256(before).hexdigest())

    def test_existing_unannotated_pack_is_not_rewritten(self):
        rows,scores=coding_fixture()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"coding.csv"
            make_case_pack(rows,scores,path,42)
            before=path.read_bytes()
            self.assertNotIn(b"\r\n",before)
            result=make_case_pack(rows,scores,path,42)
            self.assertEqual(path.read_bytes(),before)
            self.assertIn("unannotated",result["coding_status"])

    def test_different_cases_require_a_new_destination(self):
        rows,scores=coding_fixture()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"coding.csv"
            make_case_pack(rows,scores,path,42)
            before=path.read_bytes()
            changed=copy.deepcopy(rows)
            for row in changed:row["text"]+=" changed"
            with self.assertRaisesRegex(FileExistsError,"--case-pack"):
                make_case_pack(changed,scores,path,42)
            self.assertEqual(path.read_bytes(),before)
            result=make_case_pack(changed,scores,Path(folder)/"another-run.csv",42)
            self.assertFalse(result["reused_existing_pack"])

    def test_malformed_or_duplicate_identity_is_preserved_and_rejected(self):
        rows,scores=coding_fixture()
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"coding.csv"
            path.write_text("shiva_tags\nexisting human entry\n",encoding="utf-8")
            before=path.read_bytes()
            with self.assertRaises(FileExistsError):make_case_pack(rows,scores,path,42)
            self.assertEqual(path.read_bytes(),before)
            path.unlink()
            make_case_pack(rows,scores,path,42)
            with path.open(newline="",encoding="utf-8") as stream:items=list(csv.DictReader(stream))
            items[-1]["case_id"]=items[0]["case_id"]
            write_csv(path,items,CASE_FIELDS)
            before=path.read_bytes()
            with self.assertRaises(FileExistsError):make_case_pack(rows,scores,path,42)
            self.assertEqual(path.read_bytes(),before)

class RecipeSafetyTests(unittest.TestCase):
    def test_canonical_json_and_recipe_ignore_formatting_not_values(self):
        with tempfile.TemporaryDirectory() as folder:
            folder=Path(folder)
            protocol=folder/"protocol.json";settings=folder/"settings.json";prep=folder/"prep.json"
            protocol.write_text('{"seed":42}\n',encoding="utf-8",newline="\n")
            settings.write_text('{"solver":"liblinear"}\n',encoding="utf-8",newline="\n")
            prep.write_bytes(b'{"rows":40,"nested":{"b":2,"a":1}}\n')
            original=recipe(protocol,settings,prep,{"solver":"liblinear"})
            digest=sha256_json_file(prep)
            prep.write_bytes(b'\xef\xbb\xbf{\r\n  "nested": {"a":1,"b":2},\r\n  "rows":40\r\n}\r\n')
            self.assertEqual(recipe(protocol,settings,prep,{"solver":"liblinear"}),original)
            self.assertEqual(sha256_json_file(prep),digest)
            self.assertEqual(original["recipe_version"],3)
            self.assertTrue({"metrics.py","predictions.py","io.py","models.py","embeddings.py","train.py"}<=set(original["code_sha256"]))
            prep.write_text('{"rows":41,"nested":{"a":1,"b":2}}',encoding="utf-8")
            self.assertNotEqual(recipe(protocol,settings,prep,{"solver":"liblinear"}),original)

    def test_json_writer_uses_lf(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"receipt.json"
            write_json(path,{"lines":[1,2],"word":"caf\u00e9"})
            data=path.read_bytes()
            self.assertNotIn(b"\r",data)
            self.assertTrue(data.endswith(b"\n"))
            self.assertEqual(json.loads(data),{"lines":[1,2],"word":"caf\u00e9"})

    def test_portable_run_id_rejects_namespace_escapes(self):
        for value in [".","..","../outside",r"..\outside","", "run.", "NUL", "con.txt","COM1","LPT9.log",None]:
            with self.subTest(value=value),self.assertRaises(ValueError):validate_run_id(value)
        for value in ["fixture","reviewlens_v1_1_cpu","reproduction_cpu_v2","v1.2","a..b","_pilot"]:
            self.assertEqual(validate_run_id(value),value)

    def test_invalid_run_ids_fail_before_reading_or_writing(self):
        with self.assertRaises(ValueError):train_fold([],[],{},{}, "tfidf_logreg","..",None,None,None,"fixture")
        for command in ["reviewlens.train","reviewlens.results"]:
            result=subprocess.run([sys.executable,"-m",command,"--run-id",".."],cwd=ROOT,capture_output=True,text=True)
            self.assertEqual(result.returncode,2)
            self.assertIn("Run ID",result.stderr)
            self.assertNotIn("FileNotFoundError",result.stderr)


    def test_training_cli_resumes_after_preparation_report_newline_conversion(self):
        from contextlib import redirect_stdout
        import io
        from unittest.mock import patch
        import reviewlens.train as training
        from reviewlens.io import sha256_file
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);config=root/"configs/protocol.json";settings=root/"configs/models.json"
            processed=root/"data/processed/reviews.csv";manifest=root/"data/processed/manifests/iid.csv"
            prep=root/"reports/data_preparation.json"
            rows=[{"row_id":f"{i:064x}","family_id":f"family-{i}","text":("sturdy helpful excellent " if i%2 else "broken poor disappointing ")+f"item {i}",
                   "category":"fixture","rating":5 if i%2 else 1,"label":"CG" if i%2 else "OR",
                   "y":i%2,"raw_row_number":i+2,"n_words":5} for i in range(60)]
            population=[{"row_id":r["row_id"],"fold_id":"iid","role":"train" if i<40 else "validation" if i<50 else "test"} for i,r in enumerate(rows)]
            write_csv(processed,rows,list(rows[0]));write_csv(manifest,population,list(population[0]))
            write_json(config,{"protocol_version":"fixture","dataset":{"sha256":"fixture"},
                "logreg_C_grid":[.1,1,10],"filtering":{"candidate_thresholds":[.2,.5,.8,1.01],"validation_max_OR_exclusion":.05}})
            write_json(settings,{"solver":"liblinear","seed":42,"max_iter":2000,"classifier_threads":1,
                                 "tfidf":{"ngram_range":[1,2],"min_df":2}})
            data={"protocol_sha256":sha256_file(config),"source":{"dataset_sha256":"fixture"},
                  "artifacts":{"reviews.csv":{"sha256":sha256_file(processed)},
                               "manifests/iid.csv":{"sha256":sha256_file(manifest)}}}
            write_json(prep,data)
            argv=["train","--model","tfidf_logreg","--run-id","resume_v2"]
            with patch.object(training,"ROOT",root),patch("sys.argv",argv),redirect_stdout(io.StringIO()):
                training.main()
            saved=[root/"models/resume_v2/iid/tfidf_logreg.joblib",
                   root/"outputs/experiments/resume_v2/predictions/tfidf_logreg__iid.csv",
                   root/"reports/runs/resume_v2/tfidf_logreg__iid.json"]
            before=[sha256_file(path) for path in saved]
            prep.write_bytes(prep.read_bytes().replace(b"\n",b"\r\n"))
            output=io.StringIO()
            with patch.object(training,"ROOT",root),patch("sys.argv",argv),redirect_stdout(output):
                training.main()
            self.assertIn("Verified completed",output.getvalue())
            self.assertEqual([sha256_file(path) for path in saved],before)
            data["audit_note"]="changed"
            write_json(prep,data)
            with patch.object(training,"ROOT",root),patch("sys.argv",argv),self.assertRaisesRegex(ValueError,"choose a new ID"):
                training.main()
            self.assertEqual([sha256_file(path) for path in saved],before)

if __name__=="__main__":unittest.main()
