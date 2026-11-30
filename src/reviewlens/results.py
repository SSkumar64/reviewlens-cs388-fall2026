"""Produce measured result notes, figures, and a private human-review case pack."""
import argparse
from collections import defaultdict
import csv
import json
import os
from pathlib import Path
import textwrap
import numpy as np
from .io import ROOT,read_processed,write_json,write_csv,sha256_file,sha256_json_file,stable_seed,validate_run_id
from .metrics import paired_bootstrap

TEXT_MODELS=["tfidf_logreg","minilm_logreg"]
NAMES={"majority":"Majority","metadata_logreg":"Metadata","tfidf_logreg":"TF-IDF","minilm_logreg":"MiniLM"}
CASE_FIELDS=["case_id","model_id","row_id","category","rating","y_true","score_cg","correct","text",
             "shiva_tags","ashok_tags","reconciled_tags"]
ANNOTATION_FIELDS=["shiva_tags","ashok_tags","reconciled_tags"]
COMPARISON_CODE_DEPENDENCIES=["io.py","metrics.py","results.py"]

def comparison_provenance(input_hashes,processed_path,protocol_path,protocol):
    return {"cache_version":2,"prediction_files":input_hashes,
            "prepared_rows_sha256":sha256_file(processed_path),
            "protocol_json_sha256":sha256_json_file(protocol_path),
            "code_sha256":{name:sha256_file(Path(__file__).with_name(name)) for name in COMPARISON_CODE_DEPENDENCIES},
            "seed":protocol["seed"],"bootstrap_replicates":protocol["uncertainty"]["bootstrap_replicates"],
            "confidence":protocol["uncertainty"]["confidence_level"],
            "models":TEXT_MODELS,"metric":"f1_cg","macro_category":True,"threshold_a":0.5,"threshold_b":0.5}

def compare_targets(rows,scores,provenance,cache_path):
    cache_path=Path(cache_path)
    if cache_path.exists():
        cached=json.loads(cache_path.read_text())
        if cached.get("provenance")==provenance:return cached
    first,second=provenance["models"]
    comparison={**paired_bootstrap(rows,[scores[first][row["row_id"]] for row in rows],
                                  [scores[second][row["row_id"]] for row in rows],
                                  replicates=provenance["bootstrap_replicates"],seed=provenance["seed"],
                                  confidence=provenance["confidence"],metric=provenance["metric"],
                                  threshold_a=provenance["threshold_a"],threshold_b=provenance["threshold_b"],
                                  macro_category=provenance["macro_category"]),"provenance":provenance}
    write_json(cache_path,comparison)
    return comparison

def target_scores(prediction_dir,rows,run_id):
    source={row["row_id"]:row for row in rows}
    scores={model:{} for model in TEXT_MODELS}
    hashes={}
    for model in TEXT_MODELS:
        for file in sorted(Path(prediction_dir).glob(model+"__loco__*.csv")):
            hashes[file.name]=sha256_file(file)
            with file.open(encoding="utf-8",newline="") as stream:
                for raw in csv.DictReader(stream):
                    if raw["role"]!="target_test":continue
                    row_id=raw["row_id"]
                    if raw["run_id"]!=run_id or row_id not in source or raw["fold_id"]!="loco__"+source[row_id]["category"]:
                        raise ValueError("Target prediction identity mismatch.")
                    if row_id in scores[model]:raise ValueError("Repeated target identity.")
                    scores[model][row_id]=float(raw["score_cg"])
        if set(scores[model])!=set(source):
            raise ValueError("Target comparison requires all prepared reviews exactly once per model.")
    return scores,hashes

def summarize(evaluation,simulation,run_reports,protocol):
    result={"model_comparison":[],"original_exclusion_by_rating":[],"simulation_macro":[],"target_constraint_violations":[]}
    for aggregate in sorted(evaluation["target_aggregates"],key=lambda item:item["model_id"]):
        model=aggregate["model_id"]
        iid=next(item for item in evaluation["groups"] if item["model_id"]==model and item["fold_id"]=="iid" and item["role"]=="test")
        control=[item["classification"]["f1_cg"] for item in evaluation["groups"] if item["model_id"]==model and item["role"]=="source_control_test"]
        result["model_comparison"].append({
            "model_id":model,"iid_accuracy":iid["classification"]["accuracy"],"iid_f1_cg":iid["classification"]["f1_cg"],
            "target_macro_f1_cg":aggregate["macro_category_f1_cg"],"target_macro_accuracy":aggregate["macro_category_accuracy"],
            "source_control_mean_f1_cg":float(np.mean(control)),
            "target_minus_source_control_f1_cg":aggregate["macro_category_f1_cg"]-float(np.mean(control)),
            "macro_target_OR_exclusion":aggregate["macro_category_or_exclusion_rate"],
            "macro_target_CG_removal":aggregate["macro_category_cg_removal_rate"],
            "fold_training_seconds":sum(item["total_fold_seconds"] for item in run_reports if item["model_id"]==model),
        })
    for model in TEXT_MODELS:
        targets=[item for item in evaluation["groups"] if item["model_id"]==model and item["role"]=="target_test"]
        for group in ["1-2","3","4-5"]:
            values=[sub["filtering"] for item in targets for sub in item["subgroups"] if sub["kind"]=="rating_group" and sub["group"]==group]
            count=sum(value["n_or"] for value in values);removed=sum(value["n_or_removed"] for value in values)
            result["original_exclusion_by_rating"].append({"model_id":model,"rating_group":group,"n_or":count,"n_or_removed":removed,"pooled_or_exclusion":removed/count})
        for item in targets:
            rate=item["filtering_selected"]["or_exclusion_rate"]
            if rate>protocol["filtering"]["validation_max_OR_exclusion"]:result["target_constraint_violations"].append({"model_id":model,"fold_id":item["fold_id"],"target_or_exclusion":rate})
    buckets=defaultdict(list)
    for item in simulation["groups"]:
        buckets[(item["model_id"],item["threshold_policy"],item["direction"],item["n_cg_added"])].append(item)
    for (model,policy,direction,count),items in sorted(buckets.items()):
        values=[item["mean_absolute_error"] for item in items if item["mean_absolute_error"] is not None]
        result["simulation_macro"].append({"model_id":model,"threshold_policy":policy,"direction":direction,"n_cg_added":count,
            "categories":len(items),"categories_with_defined_error":len(values),
            "batches":sum(item["batches"] for item in items),
            "defined_rating_batches":sum(item["defined_rating_batches"] for item in items),
            "error_scope":"equal-category mean conditional on defined filtered ratings; categories with no defined batches omitted",
            "macro_mean_absolute_error":float(np.mean(values)) if values else None,
            "macro_coverage":float(np.mean([item["mean_coverage"] for item in items])),
            "macro_all_filtered_frequency":float(np.mean([item["all_filtered_frequency"] for item in items]))})
    return result

def make_case_pack(rows,scores,path,seed):
    """Reuse matching packs without rewriting any annotation; never replace a mismatch."""
    cases=[]
    for model in TEXT_MODELS:
        for category in sorted({row["category"] for row in rows}):
            for correct,count in [(False,4),(True,1)]:
                pool=sorted([row for row in rows if row["category"]==category and ((scores[model][row["row_id"]]>=0.5)==bool(row["y"]))==correct],key=lambda row:row["row_id"])
                if len(pool)<count:raise ValueError("Insufficient error/success support for the registered coding sample.")
                rng=np.random.default_rng(stable_seed(seed,model,category,correct))
                for choice in rng.choice(len(pool),size=count,replace=False):
                    row=pool[int(choice)]
                    cases.append({"case_id":f"case-{len(cases)+1:03d}","model_id":model,"row_id":row["row_id"],
                        "category":category,"rating":row["rating"],"y_true":row["y"],"score_cg":scores[model][row["row_id"]],
                        "correct":correct,"text":row["text"],"shiva_tags":"","ashok_tags":"","reconciled_tags":""})
    path=Path(path)
    reused=path.exists()
    if reused:
        message=("Existing coding pack differs from this run; refusing to replace it. "
                 "Keep the annotated file and choose a new --case-pack path.")
        try:
            with path.open(encoding="utf-8-sig",newline="") as stream:
                reader=csv.DictReader(stream,strict=True)
                fields=reader.fieldnames or []
                if len(fields)!=len(set(fields)) or not set(CASE_FIELDS).issubset(fields):
                    raise FileExistsError(message)
                existing=list(reader)
            actual={item["case_id"]:item for item in existing}
            expected={item["case_id"]:item for item in cases}
            if len(actual)!=len(existing) or set(actual)!=set(expected):
                raise FileExistsError(message)
            immutable=[name for name in CASE_FIELDS if name not in ANNOTATION_FIELDS]
            if any(str(actual[case_id].get(name))!=str(item[name])
                   for case_id,item in expected.items() for name in immutable):
                raise FileExistsError(message)
        except (KeyError,csv.Error,UnicodeError) as exc:
            raise FileExistsError(message) from exc
        # Preserve the complete original bytes, row order, added columns, and tags.
        annotation_rows=existing
    else:
        path.parent.mkdir(parents=True,exist_ok=True)
        # Exclusive creation also prevents concurrent runs from replacing a new pack.
        with path.open("x",encoding="utf-8",newline="") as stream:
            writer=csv.DictWriter(stream,fieldnames=CASE_FIELDS,lineterminator="\n")
            writer.writeheader();writer.writerows(cases)
        annotation_rows=cases
    counts={name:sum(bool((item.get(name) or "").strip()) for item in annotation_rows)
            for name in ANNOTATION_FIELDS}
    status=("annotation entries preserved; completion and independent agreement are not verified"
            if any(counts.values()) else "unannotated; independent human coding is still required")
    return {"model_cases":len(cases),"unique_reviews":len({item["row_id"] for item in cases}),
            "errors":sum(not item["correct"] for item in cases),"successes":sum(item["correct"] for item in cases),
            "coding_status":status,"annotation_counts":counts,"reused_existing_pack":reused,
            "private_file_sha256":sha256_file(path)}

def figures(summary,evaluation,output_dir,protocol):
    os.environ.setdefault("MPLCONFIGDIR",str(ROOT/".cache/matplotlib"))
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    colors={"majority":"#9aa6ad","metadata_logreg":"#73a5b5","tfidf_logreg":"#28678c","minilm_logreg":"#db8b34"}
    order=["majority","metadata_logreg","tfidf_logreg","minilm_logreg"]
    lookup={item["model_id"]:item for item in summary["model_comparison"]}
    fig,axes=plt.subplots(1,2,figsize=(10,4.4),layout="constrained")
    for axis,field,title in [(axes[0],"iid_f1_cg","Ordinary test split"),(axes[1],"target_macro_f1_cg","Unseen categories: equal-weight mean")]:
        values=[lookup[model][field] for model in order]
        axis.bar([NAMES[model] for model in order],values,color=[colors[model] for model in order])
        axis.set_ylim(0,1.05);axis.set_ylabel("CG-class F1");axis.set_title(title)
        for index,value in enumerate(values):axis.text(index,value+0.025,f"{value:.3f}",ha="center")
    fig.savefig(output_dir/"model_comparison.png",dpi=170);plt.close(fig)
    categories=sorted({item["fold_id"].removeprefix("loco__") for item in evaluation["groups"] if item["role"]=="target_test"})
    fig,axis=plt.subplots(figsize=(11,5),layout="constrained")
    for model in TEXT_MODELS:
        values=[next(item["classification"]["f1_cg"] for item in evaluation["groups"] if item["model_id"]==model and item["fold_id"]=="loco__"+cat and item["role"]=="target_test") for cat in categories]
        axis.plot(range(len(categories)),values,"o-",label=NAMES[model],color=colors[model])
    axis.set_xticks(range(len(categories)),[textwrap.fill(cat.removesuffix("_5").replace("_"," "),17) for cat in categories],rotation=30,ha="right")
    axis.set_ylim(0.5,1);axis.set_ylabel("CG-class F1");axis.set_title("Category transfer at the fixed 0.5 classification threshold")
    axis.grid(alpha=0.2);axis.legend(frameon=False)
    fig.savefig(output_dir/"category_transfer.png",dpi=170);plt.close(fig)
    fig,axis=plt.subplots(figsize=(8,4.5),layout="constrained")
    rating_groups=["1-2","3","4-5"];x=np.arange(3)
    for offset,model in [(-0.18,"tfidf_logreg"),(0.18,"minilm_logreg")]:
        values=[next(item for item in summary["original_exclusion_by_rating"] if item["model_id"]==model and item["rating_group"]==group) for group in rating_groups]
        axis.bar(x+offset,[100*item["pooled_or_exclusion"] for item in values],0.36,label=NAMES[model],color=colors[model])
    counts=[next(item["n_or"] for item in summary["original_exclusion_by_rating"] if item["rating_group"]==group) for group in rating_groups]
    axis.set_xticks(x,[f"{group} stars\nOR n={count:,}" for group,count in zip(rating_groups,counts)])
    axis.set_ylabel("Original reviews excluded (%)");axis.set_title("Validation-selected filters: pooled held-out originals")
    axis.legend(frameon=False);axis.grid(axis="y",alpha=0.2);axis.set_axisbelow(True)
    fig.savefig(output_dir/"original_review_exclusion.png",dpi=170);plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(11,4.4),layout="constrained")
    methods=[("none","retain_all","No filter","#777777"),("tfidf_logreg","selected","TF-IDF selected",colors["tfidf_logreg"]),("minilm_logreg","selected","MiniLM selected",colors["minilm_logreg"]),("oracle","remove_CG","Oracle reference","#222222")]
    simulation_config=protocol["rating_simulation"]
    counts=sorted(set(simulation_config["added_CG_counts"]))
    fractions=[100*count/(simulation_config["reference_OR_reviews"]+count) for count in counts]
    for axis,direction in zip(axes,simulation_config["directions"]):
        for model,policy,label,color in methods:
            values=[]
            for count in counts:
                condition="none" if count==0 else direction
                values.append(next(item["macro_mean_absolute_error"] for item in summary["simulation_macro"] if item["model_id"]==model and item["threshold_policy"]==policy and item["direction"]==condition and item["n_cg_added"]==count))
            axis.plot(fractions,values,"o--" if model=="oracle" else "o-",label=label,color=color)
        axis.set_title(direction.capitalize()+" generated-review injection")
        axis.set_xlabel("Generated share of simulated group (%)");axis.set_ylabel("Conditional absolute star error from OR reference")
        axis.grid(alpha=0.2)
    axes[0].legend(frameon=False,fontsize=9)
    fig.suptitle(f"Simulated rating recovery; conditional means across {len(categories)} categories",fontsize=12)
    fig.savefig(output_dir/"rating_simulation.png",dpi=170);plt.close(fig)

def _number(value,format_spec=".4f"):
    return format(value,format_spec) if value is not None else "undefined"

def markdown(summary,comparison,embedding,case_pack,run_id="reviewlens_v1_1_cpu",*,protocol):
    limit=100*protocol["filtering"]["validation_max_OR_exclusion"]
    simulation_config=protocol["rating_simulation"]
    added=max(simulation_config["added_CG_counts"])
    reference=simulation_config["reference_OR_reviews"]
    lines=["# Measured results checkpoint","",f"All figures and tables below come from the completed run {run_id}. OR/CG are benchmark source labels, not verified honesty. No test outcome was used to change the registered settings.","",
        "## Classification","","| Model | Ordinary test accuracy | Ordinary test CG F1 | Source-control mean CG F1 | Unseen-category mean CG F1 | Target minus source |","|---|---:|---:|---:|---:|---:|"]
    for item in summary["model_comparison"]:
        lines.append(f"| {NAMES[item['model_id']]} | {item['iid_accuracy']:.4f} | {item['iid_f1_cg']:.4f} | {item['source_control_mean_f1_cg']:.4f} | {item['target_macro_f1_cg']:.4f} | {item['target_minus_source_control_f1_cg']:+.4f} |")
    lines+=["","Source-control/target means use the same trained model within each fold. The ordinary split has a different training composition; it is contextual, not a size-controlled causal comparison.",
        "",f"Paired fixed-category CG-F1 difference (MiniLM minus TF-IDF): **{_number(comparison['estimate'],'+.4f')}**, {100*comparison['confidence']:g}% family-bootstrap interval **[{_number(comparison['ci_low'],'+.4f')}, {_number(comparison['ci_high'],'+.4f')}]**. This describes the fixed corpus/categories, not arbitrary new industries. Both models use the same categories in each comparison; a category is omitted for both if either metric is undefined.",
        "","The lexical model outperforms this frozen semantic representation on this benchmark. The length/rating baseline is above the majority control, suggesting that simple source-associated signals deserve attention. These comparisons do not identify a universal deception mechanism.",
        "","## Preservation of original reviews","","| Model | Star group | OR support | OR excluded | Exclusion rate |","|---|---|---:|---:|---:|"]
    for item in summary["original_exclusion_by_rating"]:
        lines.append(f"| {NAMES[item['model_id']]} | {item['rating_group']} | {item['n_or']:,} | {item['n_or_removed']:,} | {item['pooled_or_exclusion']:.2%} |")
    lines+=["",f"The {limit:g}% design constraint applies to overall source-validation OR exclusion; it is not a guarantee for target categories or each star group.",f"Target category/model combinations above {limit:g}% OR exclusion: **{len(summary['target_constraint_violations'])}** (listed in the JSON summary).",
        "","## Simulated rating manipulation","",f"At {added} added CG reviews per {reference} OR reference reviews ({100*added/(reference+added):g}% contamination):","","| Injection | Method | Conditional mean absolute star error | Mean retained share | Defined / total batches | All-filtered share |","|---|---|---:|---:|---:|---:|"]
    for direction in simulation_config["directions"] if added else ["none"]:
        for model,policy in [("none","retain_all"),("tfidf_logreg","selected"),("minilm_logreg","selected"),("random_matched__tfidf_logreg","selected"),("random_matched__minilm_logreg","selected"),("oracle","remove_CG")]:
            item=next(value for value in summary["simulation_macro"] if value["direction"]==direction and value["n_cg_added"]==added and value["model_id"]==model and value["threshold_policy"]==policy)
            name=NAMES.get(model,model)
            lines.append(f"| {direction} | {name} | {_number(item['macro_mean_absolute_error'])} | {item['macro_coverage']:.2%} | {item['defined_rating_batches']} / {item['batches']} | {item['macro_all_filtered_frequency']:.2%} |")
    lines+=["","Errors are conditional on batches with a defined filtered rating, followed by equal weighting of categories with at least one defined batch. Empty filtered groups have undefined error, not zero error. The table shows defined/total batches and the mean all-filtered share across categories."]
    if 0 in simulation_config["added_CG_counts"]:
        lines+=["","Without added CG reviews, no filtering has zero reference error by definition. Selected filters can still remove OR rows and shift the average:",""]
        for model in TEXT_MODELS:
            item=next(value for value in summary["simulation_macro"] if value["direction"]=="none" and value["model_id"]==model and value["threshold_policy"]=="selected")
            lines.append(f"- {NAMES[model]}: conditional mean star error {_number(item['macro_mean_absolute_error'])}; retained share {item['macro_coverage']:.2%}; defined batches {item['defined_rating_batches']} / {item['batches']}; all-filtered share {item['macro_all_filtered_frequency']:.2%}.")
    lines+=["","The positive/negative attack magnitudes differ because the original star distribution is skewed high; raw directional errors are not matched attack-severity estimates. Batches are category-matched simulations, not actual product histories. OR reference means are not objective product-quality truth. Oracle recovery is exact by construction. Conditional batch intervals and repeated use of source reviews must be disclosed.",
        "","## Runtime and limitations","",f"Frozen encoding took {embedding['encoding_seconds']:.1f} seconds on the recorded CPU configuration. {embedding['truncated_reviews']:,} of {embedding['identity']['rows']:,} reviews ({embedding['truncation_fraction']:.2%}) exceeded the 256-token limit. Fold classifier timings exclude this separately recorded shared encoding cost.",
        "","The source labels compare original Amazon text with an older generator. Success here does not establish detection of paid human reviews, current generators, restaurant/hospital/doctor reviews, or truthful experience. Near-duplicate checks cover the registered lexical rule, not unknown generation families or semantic paraphrases.",
        "","## Human analysis status","",f"A private coding pack contains {case_pack['model_cases']} model cases ({case_pack['errors']} errors, {case_pack['successes']} successes; {case_pack['unique_reviews']} unique reviews). Status: {case_pack['coding_status']}. Filled fields alone do not establish independent human coding or agreement.",
        "","## Evidence","", "- reports/evaluation_results.json: complete populations, per-category/rating/length outcomes, and 21 per-fold paired comparisons.",
        "- reports/results_summary.json: compact observed outcome tables.",
        "- reports/macro_category_comparison.json: paired overall fixed-category comparison.",
        "- reports/simulation_results.json: category/condition/control results and conditional batch intervals.",
        f"- reports/runs/{run_id}/: settings, selection, timings, and artifact hashes.",
        "- reports/figures/: measured result plots.",
        f"- {case_pack.get('path','outputs/analysis/human_error_coding.csv')}: private coding pack (not committed)."]
    return "\n".join(lines)+"\n"

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-id",default="reviewlens_v1_1_cpu")
    parser.add_argument("--config",type=Path,default=ROOT/"configs/protocol.json")
    parser.add_argument("--output-dir",type=Path,help="Write result JSON, figures and measured notes here instead of replacing published reports.")
    parser.add_argument("--evaluation",type=Path,default=ROOT/"reports/evaluation_results.json")
    parser.add_argument("--simulation",type=Path,default=ROOT/"reports/simulation_results.json")
    parser.add_argument("--case-pack",type=Path,default=ROOT/"outputs/analysis/human_error_coding.csv",
                        help="Private coding CSV; existing matching packs are reused without rewriting.")
    args=parser.parse_args()
    try:
        validate_run_id(args.run_id)
    except ValueError as exc:
        parser.error(str(exc))
    evaluation=json.loads(args.evaluation.read_text());simulation=json.loads(args.simulation.read_text())
    run_root=ROOT/"reports/runs"/args.run_id
    run_reports=[json.loads(path.read_text()) for path in run_root.glob("*.json") if path.name!="run_manifest.json"]
    protocol=json.loads(args.config.read_text())
    report_dir=args.output_dir/"reports" if args.output_dir else ROOT/"reports"
    notes_path=args.output_dir/"MEASURED_RESULTS.md" if args.output_dir else ROOT/"docs/MEASURED_RESULTS.md"
    summary=summarize(evaluation,simulation,run_reports,protocol)
    rows=sorted(read_processed(ROOT/"data/processed/reviews.csv"),key=lambda row:row["row_id"])
    scores,input_hashes=target_scores(ROOT/"outputs/experiments"/args.run_id/"predictions",rows,args.run_id)
    case_pack=make_case_pack(rows,scores,args.case_pack,protocol["seed"])
    try:
        case_pack["path"]=args.case_pack.resolve().relative_to(ROOT.resolve()).as_posix()
    except ValueError:
        case_pack["path"]=args.case_pack.name
    provenance=comparison_provenance(input_hashes,ROOT/"data/processed/reviews.csv",args.config,protocol)
    comparison=compare_targets(rows,scores,provenance,report_dir/"macro_category_comparison.json")
    summary["human_coding_pack"]=case_pack
    summary["evidence_sha256"]={"evaluation":sha256_file(args.evaluation),"simulation":sha256_file(args.simulation)}
    write_json(report_dir/"results_summary.json",summary)
    embedding=json.loads((ROOT/"reports/embedding_cache.json").read_text())
    figures(summary,evaluation,report_dir/"figures",protocol)
    notes_path.write_text(markdown(summary,comparison,embedding,case_pack,args.run_id,protocol=protocol),encoding="utf-8")
    action="Reused the existing" if case_pack["reused_existing_pack"] else "Created a new"
    print(f"Wrote measured results and figures. {action} private coding pack; annotation counts: {case_pack['annotation_counts']}.",flush=True)

if __name__=="__main__":main()
