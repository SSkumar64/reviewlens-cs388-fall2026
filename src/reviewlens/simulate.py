"""Prepare shared batches, or evaluate real validated model predictions."""
import argparse
import json
from collections import Counter
from pathlib import Path
from .io import ROOT,read_processed,write_json,write_csv,sha256_file,verify_prepared_artifacts
from .simulation import build_batches,evaluate_batch,summarize_results,SIMULATION_FIELDS
from .predictions import load_predictions,prediction_paths

def prepare_batches(rows,protocol,output,report):
    batches=build_batches(rows,protocol["rating_simulation"],protocol["seed"])
    output=Path(output);output.parent.mkdir(parents=True,exist_ok=True)
    with output.open("w",encoding="utf-8",newline="") as stream:
        for batch in batches:
            stream.write(json.dumps(batch,sort_keys=True,separators=(",",":"))+"\n")
    summary={
        "status":"batches_only_no_model_results","protocol_version":protocol["protocol_version"],
        "dataset_sha256":protocol["dataset"]["sha256"],"seed":protocol["seed"],
        "batch_count":len(batches),"batch_file_sha256":sha256_file(output),
        "by_category":dict(sorted(Counter(batch["category"] for batch in batches).items())),
        "conditions":sorted({(batch["direction"],batch["n_cg_added"]) for batch in batches}),
        "interpretation":"Category-matched simulated groups, not actual product histories or verified true ratings.",
    }
    write_json(report,summary)
    return batches

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,default=ROOT/"configs/protocol.json")
    parser.add_argument("--processed",type=Path,default=ROOT/"data/processed/reviews.csv")
    parser.add_argument("--manifests",type=Path,default=ROOT/"data/processed/manifests")
    parser.add_argument("--preparation-report",type=Path,default=ROOT/"reports/data_preparation.json")
    parser.add_argument("--batch-report",type=Path,default=ROOT/"reports/simulation_preparation.json")
    parser.add_argument("--batches",type=Path,default=ROOT/"data/processed/simulation_batches.jsonl")
    parser.add_argument("--prepare-batches",action="store_true")
    parser.add_argument("--predictions",type=Path)
    parser.add_argument("--models",nargs="+",default=["tfidf_logreg","minilm_logreg"])
    parser.add_argument("--output",type=Path,default=ROOT/"outputs/simulation/results.csv")
    parser.add_argument("--summary",type=Path,default=ROOT/"reports/simulation_results.json")
    args=parser.parse_args()
    protocol,_=verify_prepared_artifacts(args.config,args.processed,args.manifests,args.preparation_report)
    rows=read_processed(args.processed)
    if args.prepare_batches:
        batches=prepare_batches(rows,protocol,args.batches,args.batch_report)
        print(f"Prepared {len(batches)} shared batches. No prediction or performance results were created.")
        return
    if args.predictions is None:
        parser.error("--predictions is required unless --prepare-batches is selected.")
    groups=load_predictions(prediction_paths(args.predictions),rows,args.manifests,protocol)
    with args.batches.open(encoding="utf-8") as stream:
        batches=[json.loads(line) for line in stream if line.strip()]
    expected=build_batches(rows,protocol["rating_simulation"],protocol["seed"])
    if batches!=expected:
        raise ValueError("Batch IDs/content differ from the registered deterministic preparation.")
    index={row["row_id"]:row for row in rows}
    results=[]
    specs_by_category={}
    for category in sorted({batch["category"] for batch in batches}):
        fold="loco__"+category
        specs=[]
        for model in args.models:
            matches=[items for key,items in groups.items() if key[1:]==(model,fold,"target_test")]
            if len(matches)!=1:
                raise ValueError(f"Need exactly one validated target prediction run for {model}/{fold}.")
            items=matches[0]
            specs.append({"model_id":model,"threshold":items[0]["threshold_selected"],
                          "scores":{row["row_id"]:row["score_cg"] for row in items}})
        specs_by_category[category]=specs
    for batch in batches:
        results.extend(evaluate_batch(batch,index,specs_by_category[batch["category"]],seed=protocol["seed"]))
    write_csv(args.output,results,SIMULATION_FIELDS)
    write_json(args.summary,{"protocol_version":protocol["protocol_version"],
        "batch_sha256":sha256_file(args.batches),"groups":summarize_results(results,protocol["uncertainty"]["bootstrap_replicates"],protocol["seed"]),
        "interpretation":"Generated-text benchmark and simulated category groups; no real product-quality truth is established."})
    print(f"Wrote {len(results)} method/batch results to {args.output}.")

if __name__=="__main__":
    main()
