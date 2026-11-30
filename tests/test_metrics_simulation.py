import csv
import json
import math
import tempfile
import unittest
from pathlib import Path
import numpy as np
from reviewlens.data import ROW_FIELDS
from reviewlens.io import write_csv
from reviewlens.metrics import classification_metrics,filtering_metrics,select_filter_threshold,subgroup_metrics,paired_bootstrap
from reviewlens.predictions import load_predictions,REQUIRED_FIELDS
from reviewlens.splits import build_manifests,MANIFEST_FIELDS
from reviewlens.simulation import build_batches,apply_filter,evaluate_batch,summarize_results
from reviewlens.evaluate import evaluate_groups
from test_data_splits import row

class MetricTests(unittest.TestCase):
    def test_hand_calculated_metrics_and_ranking(self):
        result=classification_metrics([0,0,1,1],[0.1,0.8,0.7,0.9])
        self.assertEqual((result["tp"],result["fp"],result["tn"],result["fn"]),(2,1,1,0))
        self.assertAlmostEqual(result["accuracy"],0.75)
        self.assertAlmostEqual(result["f1_cg"],0.8)
        self.assertAlmostEqual(result["auroc"],0.75)
        self.assertAlmostEqual(result["auprc"],5/6)
        self.assertAlmostEqual(result["brier_score"],0.1875)

    def test_boundary_empty_retention_and_undefined(self):
        result=filtering_metrics([0,1],[0.5,0.5],0.5)
        self.assertEqual(result["n_retained"],0)
        self.assertIsNone(result["retained_or_fraction"])
        one_class=classification_metrics([0,0],[0.1,0.2])
        self.assertIsNone(one_class["auroc"]); self.assertIsNone(one_class["auprc"])
        json.dumps(one_class,allow_nan=False)

    def test_invalid_scores_labels_rejected(self):
        for y,scores in [([0],[float("nan")]),([0],[-0.1]),([0],[1.1]),([2],[0.2]),([] ,[]),([0],[0.1,0.2])]:
            with self.subTest(y=y,scores=scores),self.assertRaises(ValueError):
                classification_metrics(y,scores)

    def test_validation_only_threshold_ties_and_fallback(self):
        result=select_filter_threshold([0,0,1,1],[0.1,0.8,0.7,0.9],role="validation")
        self.assertAlmostEqual(result["threshold"],0.9)
        self.assertEqual(result["or_exclusion_rate"],0)
        fallback=select_filter_threshold([0,1],[0.8,0.9],[0.2],role="validation")
        self.assertEqual(fallback["threshold"],1.01)
        with self.assertRaises(ValueError):
            select_filter_threshold([0,1],[0.2,0.8],role="target_test")

    def test_subgroup_support_and_paired_bootstrap(self):
        rows=[row(0,"one",label="OR",rating=1),row(1,"two",label="OR",rating=5),row(2,"three",label="CG",rating=1),row(3,"four",label="CG",rating=5)]
        scores=[0.1,0.8,0.7,0.9]
        groups=subgroup_metrics(rows,scores,0.5,[1,2,3])
        stars=[group for group in groups if group["kind"]=="rating_group"]
        self.assertEqual(sum(group["classification"]["n"] for group in stars),4)
        same=paired_bootstrap(rows,scores,scores,replicates=50)
        self.assertEqual((same["estimate"],same["ci_low"],same["ci_high"]),(0,0,0))
        better=paired_bootstrap(rows,scores,[0.1,0.2,0.8,0.9],replicates=50)
        self.assertAlmostEqual(better["estimate"],0.2)
        self.assertEqual(better,paired_bootstrap(rows,scores,[0.1,0.2,0.8,0.9],replicates=50))

    def test_macro_bootstrap_uses_shared_defined_categories(self):
        rows=[row(0,"only original",category="a",label="OR"),
              row(1,"original",category="b",label="OR"),row(2,"generated",category="b",label="CG")]
        for first,second in [([0.1,0.1,0.9],[0.9,0.1,0.9]),([0.9,0.1,0.9],[0.1,0.1,0.9])]:
            result=paired_bootstrap(rows,first,second,replicates=30,macro_category=True)
            # Category a is undefined for one model; b is perfect for both.
            self.assertEqual((result["estimate"],result["ci_low"],result["ci_high"]),(0,0,0))
            self.assertEqual(result["valid_replicates"],30)

    def test_macro_bootstrap_with_no_shared_defined_category_is_undefined(self):
        rows=[row(0,"only original",label="OR")]
        result=paired_bootstrap(rows,[0.1],[0.9],replicates=10,macro_category=True)
        self.assertIsNone(result["estimate"])
        self.assertIsNone(result["ci_low"])
        self.assertIsNone(result["ci_high"])
        self.assertEqual(result["valid_replicates"],0)

    def test_macro_bootstrap_keeps_comparable_zero_f1(self):
        rows=[row(0,"only original",category="a",label="OR"),
              row(1,"original",category="b",label="OR"),row(2,"generated",category="b",label="CG")]
        result=paired_bootstrap(rows,[0.9,0.1,0.9],[0.9,0.1,0.1],replicates=10,macro_category=True)
        self.assertEqual(result["estimate"],-0.5)

class PredictionTests(unittest.TestCase):
    def setUp(self):
        self.directory=tempfile.TemporaryDirectory();self.addCleanup(self.directory.cleanup)
        self.base=Path(self.directory.name)
        self.rows=[row(i,f"review {i}",category="a" if i<100 else "b",label="OR" if i%2 else "CG") for i in range(200)]
        self.protocol={"protocol_version":"fixture","dataset":{"sha256":"fixture"},"seed":42,
             "iid_split":{"train":0.7,"validation":0.15,"test":0.15},"category_shift":{"source_split":[0.7,0.15,0.15]},
             "filtering":{"candidate_thresholds":[0.5,0.8,1.01],"validation_max_OR_exclusion":0.05}}
        manifests,_,_=build_manifests(self.rows,self.protocol)
        self.manifest_dir=self.base/"manifests"
        for fold,items in manifests.items(): write_csv(self.manifest_dir/(fold+".csv"),items,MANIFEST_FIELDS)
        by_id={r["row_id"]:r for r in self.rows}
        self.predictions=[]
        for assignment in manifests["iid"]:
            if assignment["role"]=="train":continue
            source=by_id[assignment["row_id"]];score=0.8 if source["y"] else 0.2
            self.predictions.append({"protocol_version":"fixture","run_id":"synthetic_test_only","model_id":"tfidf_logreg",
              "fold_id":"iid","role":assignment["role"],"row_id":source["row_id"],"category":source["category"],"rating":source["rating"],
              "y_true":source["y"],"score_cg":score,"y_pred_05":int(score>=0.5),"threshold_selected":0.8,"excluded_selected":int(score>=0.8)})

    def load(self,predictions=None):
        path=self.base/"predictions.csv"
        write_csv(path,self.predictions if predictions is None else predictions,sorted(REQUIRED_FIELDS))
        return load_predictions([path],self.rows,self.manifest_dir,self.protocol)

    def test_validated_predictions_evaluate(self):
        groups=self.load()
        result=evaluate_groups(groups,self.rows,self.manifest_dir)
        self.assertEqual(len(result),2)
        self.assertTrue(all(item["classification"]["accuracy"]==1 for item in result))

    def test_partial_population_duplicate_and_wrong_metadata_rejected(self):
        cases=[self.predictions[:-1],self.predictions+[self.predictions[0]],
               [{**self.predictions[0],"rating":1}]+self.predictions[1:]]
        for predictions in cases:
            with self.subTest(case=len(predictions)),self.assertRaises(ValueError):self.load(predictions)

    def test_test_tuned_threshold_rejected(self):
        changed=[]
        for item in self.predictions:
            if item["role"]=="test":
                item={**item,"threshold_selected":0.95,"excluded_selected":0}
            changed.append(item)
        with self.assertRaisesRegex(ValueError,"validation-only"):
            self.load(changed)

    def test_complete_cli_flow_on_synthetic_data_only(self):
        import subprocess
        import sys
        from reviewlens.io import sha256_file,write_json
        self.protocol["category_shift"]["outer_folds"]=2
        self.protocol["rating_simulation"]={"reference_OR_reviews":10,"added_CG_counts":[0,2],"directions":{"positive":[4,5]},"replicates_per_category_condition":2}
        self.protocol["uncertainty"]={"bootstrap_replicates":20}
        processed=self.base/"processed.csv"
        write_csv(processed,self.rows,ROW_FIELDS)
        config=self.base/"protocol.json";write_json(config,self.protocol)
        audit=self.base/"preparation.json"
        artifacts={"reviews.csv":{"sha256":sha256_file(processed)}}
        for path in self.manifest_dir.glob("*.csv"):
            artifacts["manifests/"+path.name]={"sha256":sha256_file(path)}
        write_json(audit,{"protocol_sha256":sha256_file(config),"source":{"dataset_sha256":"fixture"},"artifacts":artifacts})
        manifests,_,_=build_manifests(self.rows,self.protocol)
        by_id={item["row_id"]:item for item in self.rows}
        predictions=[]
        for assignments in manifests.values():
            for assignment in assignments:
                if assignment["role"]=="train":continue
                source=by_id[assignment["row_id"]]
                score=0.8 if source["y"] else 0.2
                predictions.append({"protocol_version":"fixture","run_id":"synthetic_test_only","model_id":"tfidf_logreg",
                    "fold_id":assignment["fold_id"],"role":assignment["role"],"row_id":source["row_id"],
                    "category":source["category"],"rating":source["rating"],"y_true":source["y"],"score_cg":score,
                    "y_pred_05":int(score>=0.5),"threshold_selected":0.8,"excluded_selected":int(score>=0.8)})
        prediction_file=self.base/"synthetic_predictions.csv";write_csv(prediction_file,predictions,sorted(REQUIRED_FIELDS))
        common=["--config",str(config),"--processed",str(processed),"--manifests",str(self.manifest_dir),"--preparation-report",str(audit)]
        evaluation=self.base/"synthetic_evaluation.json"
        subprocess.run([sys.executable,"-m","reviewlens.evaluate","--predictions",str(prediction_file),"--output",str(evaluation),*common],check=True,capture_output=True,text=True)
        report=json.loads(evaluation.read_text())
        self.assertTrue(report["target_aggregates"][0]["complete"])
        self.assertEqual(report["target_aggregates"][0]["categories_observed"],2)
        batches=self.base/"batches.jsonl"
        subprocess.run([sys.executable,"-m","reviewlens.simulate","--prepare-batches","--batches",str(batches),"--batch-report",str(self.base/"batch_report.json"),*common],check=True,capture_output=True,text=True)
        summary=self.base/"synthetic_simulation.json"
        subprocess.run([sys.executable,"-m","reviewlens.simulate","--predictions",str(prediction_file),"--models","tfidf_logreg","--batches",str(batches),"--output",str(self.base/"results.csv"),"--summary",str(summary),*common],check=True,capture_output=True,text=True)
        result=json.loads(summary.read_text())
        self.assertTrue(all(item["mean_absolute_error"]==0 for item in result["groups"] if item["model_id"]=="oracle"))
        # Tampering with a split must fail before evaluating scores.
        with (self.manifest_dir/"iid.csv").open("a") as stream:stream.write("\n")
        rejected=subprocess.run([sys.executable,"-m","reviewlens.evaluate","--predictions",str(prediction_file),"--output",str(evaluation),*common],capture_output=True,text=True)
        self.assertNotEqual(rejected.returncode,0)
        self.assertIn("Manifest checksum mismatch",rejected.stderr)

class SimulationTests(unittest.TestCase):
    def setUp(self):
        self.rows=[row(0,"original first",rating=1),row(1,"original second",rating=3),
                   row(2,"generated positive",label="CG",rating=5),
                   row(3,"generated negative",label="CG",rating=1)]
        self.index={r["row_id"]:r for r in self.rows}
        self.batch={"simulation_id":"fixture","category":"a","direction":"positive","replicate":0,"reference_seed":42,
                    "reference_ids":[self.rows[0]["row_id"],self.rows[1]["row_id"]],"injection_ids":[self.rows[2]["row_id"]],
                    "n_or_reference":2,"n_cg_added":1,"actual_contamination_fraction":1/3}

    def test_no_filter_oracle_and_attack_direction(self):
        scores={r["row_id"]:float(r["y"]) for r in self.rows}
        results=evaluate_batch(self.batch,self.index,[{"model_id":"fixture_model","scores":scores,"threshold":0.5}],random_draws=5)
        baseline,oracle=results[:2]
        self.assertEqual(baseline["reference_mean"],2)
        self.assertEqual(baseline["raw_mean"],3)
        self.assertEqual(baseline["absolute_error"],1)
        self.assertEqual(oracle["absolute_error"],0)
        self.assertEqual(results[2]["n_cg_removed"],1)
        self.assertEqual(results[2]["n_or_removed"],0)
        self.assertEqual(results[3]["n_retained"],results[2]["n_retained"])
        negative={**self.batch,"direction":"negative","injection_ids":[self.rows[3]["row_id"]]}
        result=apply_filter(negative,self.index,model_id="none",policy="all",keep=[True]*3)
        self.assertLess(result["raw_mean"],result["reference_mean"])

    def test_all_filtered_is_explicit_and_not_zero_error(self):
        scores={r["row_id"]:1.0 for r in self.rows}
        result=apply_filter(self.batch,self.index,model_id="fixture",policy="all_removed",threshold=0,scores=scores)
        self.assertTrue(result["all_filtered"]);self.assertIsNone(result["absolute_error"])
        self.assertIsNone(result["filtered_mean"])

    def test_zero_attack_can_still_be_harmed(self):
        batch={**self.batch,"direction":"none","injection_ids":[],"n_cg_added":0,"actual_contamination_fraction":0}
        result=apply_filter(batch,self.index,model_id="fixture",policy="wrong_filter",keep=[True,False])
        self.assertEqual(result["absolute_error"],1)
        self.assertEqual(result["n_or_removed"],1)

    def test_shared_batches_reproducible_and_zero_not_duplicated(self):
        rows=[]
        for category in ["a","b"]:
            for label,stars in [("OR",3),("CG",1),("CG",5)]:
                for _ in range(4):rows.append(row(len(rows),"fixture",category=category,label=label,rating=stars))
        config={"reference_OR_reviews":2,"added_CG_counts":[0,1,2],"directions":{"positive":[4,5],"negative":[1,2]},"replicates_per_category_condition":3}
        batches=build_batches(rows,config)
        self.assertEqual(batches,build_batches(list(reversed(rows)),config))
        self.assertEqual(len(batches),30)
        self.assertEqual(sum(batch["n_cg_added"]==0 for batch in batches),6)
        for batch in batches:
            ids=batch["reference_ids"]+batch["injection_ids"]
            self.assertEqual(len(ids),len(set(ids)))

    def test_summary_tracks_undefined_batches(self):
        baseline=apply_filter(self.batch,self.index,model_id="none",policy="all",keep=[True]*3)
        empty=apply_filter(self.batch,self.index,model_id="fixture",policy="empty",keep=[False]*3)
        groups=summarize_results([baseline,empty],replicates=20)
        failed=next(item for item in groups if item["model_id"]=="fixture")
        self.assertEqual(failed["all_filtered_frequency"],1)
        self.assertIsNone(failed["mean_absolute_error"])
        self.assertEqual(failed["defined_rating_batches"],0)

if __name__=="__main__":unittest.main()
