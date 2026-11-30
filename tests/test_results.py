import copy
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from reviewlens.io import write_json
import reviewlens.results as results


def reporting_fixture():
    protocol={"seed":7,"filtering":{"validation_max_OR_exclusion":0.2},
              "uncertainty":{"bootstrap_replicates":10,"confidence_level":0.9},
              "rating_simulation":{"reference_OR_reviews":7,"added_CG_counts":[0,3],
                                   "directions":{"positive":[4,5],"negative":[1,2]}}}
    evaluation={"target_aggregates":[],"groups":[]}
    for model in ["majority","metadata_logreg",*results.TEXT_MODELS]:
        evaluation["target_aggregates"].append({"model_id":model,"macro_category_f1_cg":0.75,
            "macro_category_accuracy":0.8,"macro_category_or_exclusion_rate":0.1,"macro_category_cg_removal_rate":0.8})
        for role,fold in [("test","iid"),("source_control_test","loco__a"),("target_test","loco__a"),("target_test","loco__b")]:
            evaluation["groups"].append({"model_id":model,"fold_id":fold,"role":role,
                "classification":{"accuracy":0.8,"f1_cg":0.75},"filtering_selected":{"or_exclusion_rate":0.1},
                "subgroups":[{"kind":"rating_group","group":group,"filtering":{"n_or":10,"n_or_removed":1}}
                             for group in ["1-2","3","4-5"]]})
    simulation={"groups":[]}
    methods=[("none","retain_all"),("tfidf_logreg","selected"),("minilm_logreg","selected"),
             ("random_matched__tfidf_logreg","selected"),("random_matched__minilm_logreg","selected"),("oracle","remove_CG")]
    for model,policy in methods:
        for direction,count in [("none",0),("positive",3),("negative",3)]:
            for category in ["a","b"]:
                defined=2
                if direction=="positive" and model=="tfidf_logreg":defined=0 if category=="a" else 1
                if direction=="positive" and model=="minilm_logreg":defined=0
                simulation["groups"].append({"model_id":model,"threshold_policy":policy,"direction":direction,
                    "n_cg_added":count,"category":category,"batches":2,"defined_rating_batches":defined,
                    "mean_absolute_error":0.2 if defined else None,"mean_coverage":0.5 if defined else 0,
                    "all_filtered_frequency":1-defined/2})
    return protocol,evaluation,simulation


class ResultReportingTests(unittest.TestCase):
    def test_conditional_errors_expose_missing_batches_and_categories(self):
        protocol,evaluation,simulation=reporting_fixture()
        summary=results.summarize(evaluation,simulation,[],protocol)
        item=next(item for item in summary["simulation_macro"] if item["model_id"]=="tfidf_logreg" and item["direction"]=="positive")
        self.assertEqual(item["macro_mean_absolute_error"],0.2)
        self.assertEqual((item["categories_with_defined_error"],item["categories"]),(1,2))
        self.assertEqual((item["defined_rating_batches"],item["batches"]),(1,4))
        self.assertEqual(item["macro_all_filtered_frequency"],0.75)
        self.assertEqual(summary["target_constraint_violations"],[])
        protocol["filtering"]["validation_max_OR_exclusion"]=0.05
        self.assertEqual(len(results.summarize(evaluation,simulation,[],protocol)["target_constraint_violations"]),4)

    def test_notes_use_protocol_and_show_undefined_error_with_coverage(self):
        protocol,evaluation,simulation=reporting_fixture()
        summary=results.summarize(evaluation,simulation,[],protocol)
        comparison={"estimate":0,"ci_low":-0.1,"ci_high":0.1,"confidence":0.9}
        embedding={"encoding_seconds":1,"truncated_reviews":0,"identity":{"rows":1},"truncation_fraction":0}
        pack={"model_cases":0,"errors":0,"successes":0,"unique_reviews":0,"coding_status":"fixture"}
        notes=results.markdown(summary,comparison,embedding,pack,"fixture",protocol=protocol)
        self.assertIn("20% design constraint",notes)
        self.assertIn("3 added CG reviews per 7 OR reference reviews (30% contamination)",notes)
        self.assertIn("90% family-bootstrap interval",notes)
        self.assertIn("1 / 4 | 75.00%",notes)
        self.assertIn("| positive | MiniLM | undefined |",notes)

    def test_plot_contamination_coordinates_come_from_protocol(self):
        import matplotlib.axes
        protocol,evaluation,simulation=reporting_fixture()
        summary=results.summarize(evaluation,simulation,[],protocol)
        seen=[]
        original=matplotlib.axes.Axes.plot
        def capture(axis,x,y,*args,**kwargs):
            seen.append(list(x))
            return original(axis,x,y,*args,**kwargs)
        with tempfile.TemporaryDirectory() as directory,patch.object(matplotlib.axes.Axes,"plot",capture):
            results.figures(summary,evaluation,directory,protocol)
        self.assertEqual(seen.count([0,30]),8)


class ComparisonCacheTests(unittest.TestCase):
    def test_code_and_protocol_changes_invalidate_comparison_cache(self):
        protocol,_,_=reporting_fixture()
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory)
            source=root/"source";source.mkdir()
            for name in results.COMPARISON_CODE_DEPENDENCIES:
                shutil.copyfile(Path(results.__file__).with_name(name),source/name)
            processed=root/"processed.csv";processed.write_text("synthetic fixture",encoding="utf-8")
            config=root/"protocol.json";write_json(config,protocol)
            cache=root/"comparison.json"
            rows=[{"row_id":"r"}]
            scores={model:{"r":0.5} for model in results.TEXT_MODELS}
            with patch.object(results,"__file__",str(source/"results.py")):
                provenance=results.comparison_provenance({"fixture.csv":"hash"},processed,config,protocol)
                # Old prediction-only provenance must not pass the new cache check.
                write_json(cache,{"provenance":{"prediction_files":{"fixture.csv":"hash"}},"estimate":999})
                with patch.object(results,"paired_bootstrap",return_value={"estimate":0.25}) as bootstrap:
                    self.assertEqual(results.compare_targets(rows,scores,provenance,cache)["estimate"],0.25)
                    bootstrap.assert_called_once()
                    self.assertEqual(bootstrap.call_args.kwargs["confidence"],0.9)
                with patch.object(results,"paired_bootstrap",side_effect=AssertionError("cache missed")):
                    results.compare_targets(rows,scores,provenance,cache)
                for name in results.COMPARISON_CODE_DEPENDENCIES:
                    path=source/name;original=path.read_bytes();path.write_bytes(original+b"\n# source changed\n")
                    changed=results.comparison_provenance({"fixture.csv":"hash"},processed,config,protocol)
                    self.assertNotEqual(changed,provenance)
                    with patch.object(results,"paired_bootstrap",return_value={"estimate":0.25}) as bootstrap:
                        results.compare_targets(rows,scores,changed,cache)
                        bootstrap.assert_called_once()
                    path.write_bytes(original)
                changed_protocol=copy.deepcopy(protocol);changed_protocol["uncertainty"]["bootstrap_replicates"]=20
                write_json(config,changed_protocol)
                changed=results.comparison_provenance({"fixture.csv":"hash"},processed,config,changed_protocol)
                with patch.object(results,"paired_bootstrap",return_value={"estimate":0.25}) as bootstrap:
                    results.compare_targets(rows,scores,changed,cache)
                    self.assertEqual(bootstrap.call_args.kwargs["replicates"],20)


if __name__=="__main__":unittest.main()
