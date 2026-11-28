"""Evaluate validated prediction CSVs without training any models."""
import argparse
import csv
import json
from pathlib import Path
from .io import ROOT, read_processed, write_json, verify_prepared_artifacts
from .metrics import classification_metrics, filtering_metrics, subgroup_metrics, length_cutpoints, paired_bootstrap
from .predictions import load_predictions, prediction_paths

def evaluate_groups(groups, processed, manifest_dir):
    index = {row["row_id"]: row for row in processed}
    result = []
    for (run_id,model,fold,role), rows in sorted(groups.items()):
        with (Path(manifest_dir)/(fold+".csv")).open(encoding="utf-8",newline="") as stream:
            train = [index[row["row_id"]] for row in csv.DictReader(stream) if row["role"]=="train"]
        cuts = length_cutpoints(train)
        y, scores = [row["y"] for row in rows], [row["score_cg"] for row in rows]
        threshold = rows[0]["threshold_selected"]
        result.append({"run_id":run_id,"model_id":model,"fold_id":fold,"role":role,
                       "classification":classification_metrics(y,scores),
                       "filtering_fixed":filtering_metrics(y,scores,0.5),
                       "filtering_selected":filtering_metrics(y,scores,threshold),
                       "training_length_cutpoints":cuts,
                       "subgroups":subgroup_metrics(rows,scores,threshold,cuts)})
    return result

def aggregate_targets(results, expected_categories=10):
    from collections import defaultdict
    import numpy as np
    groups = defaultdict(list)
    for result in results:
        if result["role"] == "target_test":
            groups[(result["run_id"], result["model_id"])].append(result)
    output = []
    for (run_id, model), items in sorted(groups.items()):
        folds = [item["fold_id"] for item in items]
        if len(folds) != len(set(folds)):
            raise ValueError("Duplicate target fold in one run/model.")
        record = {"run_id":run_id,"model_id":model,"categories_observed":len(folds),
                  "categories_expected":expected_categories,"complete":len(folds)==expected_categories,
                  "weighting":"equal category weights; partial runs explicitly labeled"}
        for metric in ["accuracy","f1_cg","macro_f1","auroc","auprc"]:
            values=[item["classification"][metric] for item in items if item["classification"][metric] is not None]
            record["macro_category_"+metric]=float(np.mean(values)) if values else None
        for metric in ["coverage","or_exclusion_rate","cg_removal_rate"]:
            values=[item["filtering_selected"][metric] for item in items if item["filtering_selected"][metric] is not None]
            record["macro_category_"+metric]=float(np.mean(values)) if values else None
        output.append(record)
    return output

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--predictions",type=Path,required=True)
    parser.add_argument("--processed",type=Path,default=ROOT/"data/processed/reviews.csv")
    parser.add_argument("--manifests",type=Path,default=ROOT/"data/processed/manifests")
    parser.add_argument("--config",type=Path,default=ROOT/"configs/protocol.json")
    parser.add_argument("--preparation-report",type=Path,default=ROOT/"reports/data_preparation.json")
    parser.add_argument("--output",type=Path,default=ROOT/"outputs/evaluation.json")
    parser.add_argument("--compare",nargs=2,metavar=("MODEL_A","MODEL_B"))
    args=parser.parse_args()
    protocol,_=verify_prepared_artifacts(args.config,args.processed,args.manifests,args.preparation_report)
    processed=read_processed(args.processed)
    groups=load_predictions(prediction_paths(args.predictions),processed,args.manifests,protocol)
    comparisons=[]
    if args.compare:
        for fold,role in sorted({(key[2],key[3]) for key in groups if key[3] in {"test","target_test","source_control_test"}}):
            chosen=[]
            for model in args.compare:
                available=[rows for key,rows in groups.items() if key[1:]==(model,fold,role)]
                if len(available)!=1:
                    raise ValueError("Comparison requires exactly one run per model/fold/role.")
                chosen.append(available[0])
            a,b=chosen
            if [row["row_id"] for row in a] != [row["row_id"] for row in b]:
                raise ValueError("Paired models have different row IDs.")
            comparisons.append({"fold_id":fold,"role":role,"models":args.compare,
                **paired_bootstrap(a,[row["score_cg"] for row in a],[row["score_cg"] for row in b],
                    replicates=protocol["uncertainty"]["bootstrap_replicates"],seed=protocol["seed"])})
    results=evaluate_groups(groups,processed,args.manifests)
    write_json(args.output,{"protocol_version":protocol["protocol_version"],
        "groups":results,"target_aggregates":aggregate_targets(results,protocol["category_shift"]["outer_folds"]),"paired_comparisons":comparisons,
        "interpretation":"Metrics of supplied benchmark predictions; OR is not verified honesty."})
    print(f"Evaluated {len(groups)} prediction groups; wrote {args.output}.")

if __name__=="__main__":
    main()
