import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import numpy as np
from reviewlens.models import ReviewModel,cg_probability
from reviewlens.embeddings import cache_identity,ensure_cache
from reviewlens.io import write_json,sha256_file
from reviewlens.train import train_fold

SETTINGS={"seed":42,"solver":"liblinear","max_iter":2000,
          "tfidf":{"ngram_range":[1,2],"min_df":2,"max_features":100000,"sublinear_tf":True,"stop_words":None},
          "embedding":{"dimension":384,"model_id":"fixture","revision":"fixture","max_sequence_length":256,"normalize_embeddings":True,"batch_size":8,"torch_threads":1,"device":"cpu"}}

def fixture_rows(n=40):
    return [{"row_id":f"{i:064x}","family_id":f"family-{i}","text":("excellent helpful sturdy " if i%2 else "poor broken disappointing ")+f"item number {i}",
             "category":"fixture","rating":5 if i%2 else 1,"label":"CG" if i%2 else "OR","y":i%2,"n_words":6,"raw_row_number":i+2} for i in range(n)]

class ModelTests(unittest.TestCase):
    def test_cg_column_is_selected_by_identity(self):
        class Reversed:
            classes_=np.asarray([1,0])
            def predict_proba(self,x):return np.asarray([[0.8,0.2]])
        self.assertEqual(cg_probability(Reversed(),np.ones((1,1))).tolist(),[0.8])

    def test_majority_ties_choose_OR(self):
        model=ReviewModel("majority",settings=SETTINGS).fit(fixture_rows(4))
        self.assertEqual(model.predict_score(fixture_rows(2)).tolist(),[0,0])

    def test_features_are_training_only_and_model_roundtrip(self):
        rows=fixture_rows()
        for kind in ["metadata_logreg","tfidf_logreg"]:
            with self.subTest(kind=kind):
                model=ReviewModel(kind,settings=SETTINGS).fit(rows)
                before=model.predict_score(rows)
                self.assertTrue(np.all((before>=0)&(before<=1)))
                with tempfile.TemporaryDirectory() as directory:
                    path=Path(directory)/"model.joblib";model.save(path)
                    np.testing.assert_allclose(before,ReviewModel.load(path).predict_score(rows))
                if kind=="tfidf_logreg":
                    heldout=copy.deepcopy(rows[:1]);heldout[0]["text"]="exclusiveheldoutword"
                    model.predict_score(heldout)
                    self.assertNotIn("exclusiveheldoutword",model.vectorizer.vocabulary_)
                    effects=model.feature_contributions(rows[1])
                    self.assertTrue(effects)
                    self.assertTrue(all("contribution_to_cg_logit" in effect for effect in effects))

    def test_frozen_embedding_classifier_without_network(self):
        rows=fixture_rows()
        embeddings=np.zeros((len(rows),384),dtype=np.float32)
        embeddings[:,0]=np.asarray([1 if row["y"] else -1 for row in rows])
        model=ReviewModel("minilm_logreg",settings=SETTINGS).fit(rows,embeddings)
        scores=model.predict_score(rows,embeddings)
        self.assertGreater(float(np.mean(scores[1::2])),float(np.mean(scores[0::2])))
        with self.assertRaises(ValueError):model.predict_score(rows,np.zeros((len(rows),12)))

    def test_cache_reuse_checks_identity_and_matrix_hash(self):
        rows=fixture_rows(4);settings=SETTINGS["embedding"]
        identity=cache_identity(rows,settings,"fixture-dataset")
        key=hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()[:24]
        with tempfile.TemporaryDirectory() as directory:
            directory=Path(directory);matrix_path=directory/(key+".npy")
            np.save(matrix_path,np.ones((4,384),dtype=np.float32))
            write_json(directory/(key+".json"),{"identity":identity,"matrix_sha256":sha256_file(matrix_path)})
            with patch("reviewlens.embeddings.get_encoder",side_effect=AssertionError("must not download")):
                matrix,_=ensure_cache(rows,settings,directory,"fixture-dataset",progress=lambda text:None)
                self.assertEqual(matrix.shape,(4,384))
                del matrix
                np.save(matrix_path,np.zeros((4,384),dtype=np.float32))
                with self.assertRaisesRegex(ValueError,"integrity"):
                    ensure_cache(rows,settings,directory,"fixture-dataset",progress=lambda text:None)

    def test_training_uses_validation_and_can_resume(self):
        rows=fixture_rows(60)
        manifest=[{"row_id":row["row_id"],"fold_id":"iid","role":"train" if i<40 else "validation" if i<50 else "test"} for i,row in enumerate(rows)]
        protocol={"protocol_version":"fixture","logreg_C_grid":[0.1,1,10],"filtering":{"candidate_thresholds":[0.2,0.5,0.8,1.01],"validation_max_OR_exclusion":0.05}}
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory)
            kwargs=dict(rows=rows,manifest=manifest,protocol=protocol,settings=SETTINGS,model_id="tfidf_logreg",
                        run_id="fixture",output_root=base/"predictions",model_root=base/"models",report_root=base/"reports",recipe_hash="fixture")
            result=train_fold(**kwargs)
            self.assertFalse(result["test_metrics_used_for_selection"])
            self.assertEqual(result["counts"],{"train":40,"validation":10,"test":10})
            self.assertEqual(len(result["candidates"]),3)
            self.assertEqual(result,train_fold(**kwargs))

if __name__=="__main__":unittest.main()
