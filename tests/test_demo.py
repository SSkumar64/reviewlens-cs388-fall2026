import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from streamlit.testing.v1 import AppTest
from reviewlens.demo_logic import parse_csv_bytes,parse_pasted,score_rows,filter_rows,summarize_rows,group_summaries,export_csv,draw_sample,rating_distribution,flagged_label_counts
from reviewlens.models import ReviewModel
from reviewlens.io import ROOT
from test_models import fixture_rows,SETTINGS

class DemoLogicTests(unittest.TestCase):
    def model(self):
        model=ReviewModel("tfidf_logreg",settings=SETTINGS).fit(fixture_rows())
        model.metadata={"threshold_selected":0.5,"training_categories":["Electronics_5"]}
        return model

    def test_csv_validation_preserves_missing_ratings_and_reports_invalid(self):
        rows,errors=parse_csv_bytes(b'text,rating,category,group_id\n"helpful, sturdy",5,Electronics,p1\nbroken,,Hospital,p2\ninvalid,6,,p2\n,1,,p2\n')
        self.assertEqual(len(rows),2);self.assertEqual(len(errors),2)
        self.assertIsNone(rows[1]["rating"]);self.assertEqual(rows[0]["text"],"helpful, sturdy")
        scored=score_rows(self.model(),rows)
        self.assertFalse(scored[0]["untested_category"]);self.assertTrue(scored[1]["untested_category"])

    def test_empty_ratings_and_all_filtered_averages(self):
        rows,_=parse_pasted("excellent sturdy\npoor broken","5,1")
        scored=score_rows(self.model(),rows)
        removed=filter_rows(scored,0)
        summary=summarize_rows(removed)
        self.assertEqual(summary["original_mean"],3)
        self.assertEqual(summary["retained"],0)
        self.assertIsNone(summary["filtered_mean"])
        retained=filter_rows(scored,1.01)
        self.assertEqual(summarize_rows(retained)["filtered_mean"],3)
        exported,errors=parse_csv_bytes(export_csv(retained))
        self.assertEqual(len(exported),2);self.assertFalse(errors)

    def test_groups_and_input_contract_errors(self):
        rows,_=parse_csv_bytes(b'text,rating,group_id\na,1,a\nb,5,b\n')
        result=group_summaries(filter_rows(score_rows(self.model(),rows),1.01))
        self.assertEqual([group["original_mean"] for group in result],[1,5])
        for value in [b'bad,rating\ntext,5\n',b'text,text\na,b\n',b'\xff']:
            with self.assertRaises(ValueError):parse_csv_bytes(value)
        with self.assertRaises(ValueError):parse_pasted("one\ntwo","5")

    def test_sample_is_seeded_balanced_and_scoreable(self):
        records=[{"text":f"review number {i}","rating":str(1+i%5),"category":"Electronics_5","label":"CG" if i%2 else "OR"} for i in range(60)]
        first=draw_sample(records,size=20);second=draw_sample(records,size=20)
        self.assertEqual(first,second);self.assertEqual(len(first),20)
        self.assertEqual(sum(row["benchmark_label"]=="CG" for row in first),10)
        scored=filter_rows(score_rows(self.model(),first),0.5)
        counts=flagged_label_counts(scored)
        self.assertEqual(counts["total_cg"],10);self.assertLessEqual(counts["flagged_cg"],counts["flagged"])
        self.assertEqual(sum(item["All reviews"] for item in rating_distribution(scored)),20)

    def test_label_counts_absent_without_benchmark_labels(self):
        rows,_=parse_pasted("excellent sturdy\npoor broken","5,1")
        scored=filter_rows(score_rows(self.model(),rows),0.5)
        self.assertIsNone(flagged_label_counts(scored))
        self.assertEqual(rating_distribution(filter_rows(scored,1.01))[4],{"stars":5,"All reviews":1,"Retained":1})

class AppTests(unittest.TestCase):
    def test_no_model_has_clear_setup_state(self):
        with tempfile.TemporaryDirectory() as directory,patch.dict(os.environ,{"REVIEWLENS_MODEL_DIR":directory}):
            app=AppTest.from_file(str(ROOT/"src/reviewlens/demo.py"),default_timeout=20).run()
            self.assertFalse(app.exception)
            self.assertTrue(app.info)

    def test_paste_scoring_threshold_and_saved_model(self):
        with tempfile.TemporaryDirectory() as directory:
            model=ReviewModel("tfidf_logreg",settings=SETTINGS).fit(fixture_rows())
            model.metadata={"threshold_selected":0.5,"training_categories":["Electronics_5"]}
            model.save(Path(directory)/"fixture_run/iid/tfidf_logreg.joblib")
            with patch.dict(os.environ,{"REVIEWLENS_MODEL_DIR":directory}):
                app=AppTest.from_file(str(ROOT/"src/reviewlens/demo.py"),default_timeout=20).run()
                self.assertFalse(app.exception)
                app.text_area(key="pasted_reviews").set_value("excellent helpful sturdy\npoor broken disappointing")
                app.text_input(key="pasted_ratings").set_value("5,1")
                app.button(key="analyze").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.metric[0].value,"2")
                self.assertEqual(app.metric[2].value,"3.00 / 5")
                app.slider[0].set_value(0.0).run()
                self.assertFalse(app.exception)
                self.assertEqual(app.metric[1].value,"0")
                self.assertEqual(app.metric[3].value,"Unavailable")
                app.checkbox[0].check().run()
                self.assertEqual(app.metric[1].value,"2")
                self.assertEqual(app.metric[3].value,"3.00 / 5")

    def test_csv_upload_scoring_and_invalid_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            model=ReviewModel("tfidf_logreg",settings=SETTINGS).fit(fixture_rows())
            model.metadata={"threshold_selected":0.5,"training_categories":["Electronics_5"]}
            model.save(Path(directory)/"fixture_run/iid/tfidf_logreg.joblib")
            with patch.dict(os.environ,{"REVIEWLENS_MODEL_DIR":directory}):
                app=AppTest.from_file(str(ROOT/"src/reviewlens/demo.py"),default_timeout=20).run()
                content=b'text,rating,category,group_id\nexcellent sturdy,5,Electronics,one\npoor broken,1,Hospital,two\ninvalid rating,6,Electronics,one\n'
                app.file_uploader[0].set_value(("reviews.csv",content,"text/csv")).run()
                app.button(key="analyze").click().run()
                self.assertFalse(app.exception)
                self.assertEqual(app.metric[0].value,"2")
                self.assertEqual(app.metric[2].value,"3.00 / 5")
                self.assertTrue(any("invalid rows" in element.value for element in app.info))
                app.slider[0].set_value(0).run()
                self.assertTrue(any("invalid rows" in element.value for element in app.info))

    def test_all_invalid_csv_shows_rejected_rows(self):
        with tempfile.TemporaryDirectory() as directory:
            model=ReviewModel("tfidf_logreg",settings=SETTINGS).fit(fixture_rows())
            model.metadata={"threshold_selected":0.5,"training_categories":["Electronics_5"]}
            model.save(Path(directory)/"fixture_run/iid/tfidf_logreg.joblib")
            with patch.dict(os.environ,{"REVIEWLENS_MODEL_DIR":directory}):
                app=AppTest.from_file(str(ROOT/"src/reviewlens/demo.py"),default_timeout=20).run()
                app.file_uploader[0].set_value(("bad.csv",b"text,rating\nBad stars,6\n,2\n","text/csv")).run()
                app.button(key="analyze").click().run()
                self.assertFalse(app.exception)
                self.assertTrue(any("2 rows were rejected" in element.value for element in app.warning))
                self.assertIn("csv_row",app.dataframe[0].value.columns)

if __name__=="__main__":unittest.main()
