"""Fit registered models with source-validation selection and complete predictions."""
import argparse
import copy
import csv
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import time
import psutil
from threadpoolctl import threadpool_limits
from .io import ROOT,read_processed,sha256_file,sha256_json_file,validate_run_id,write_json,write_csv,verify_prepared_artifacts
from .models import ReviewModel,MODEL_IDS,labels
from .metrics import classification_metrics,select_filter_threshold
from .predictions import REQUIRED_FIELDS

CODE_DEPENDENCIES=["embeddings.py","io.py","metrics.py","models.py","predictions.py","train.py"]
PREDICTION_FIELDS=["protocol_version","run_id","model_id","fold_id","role","row_id","category","rating","y_true","score_cg","y_pred_05","threshold_selected","excluded_selected"]

def recipe(protocol_path,settings_path,preparation_report,settings):
    return {
        "recipe_version":3,"json_hashing":"canonical UTF-8 JSON with sorted keys",
        "protocol_json_sha256":sha256_json_file(protocol_path),
        "settings_json_sha256":sha256_json_file(settings_path),
        "preparation_report_json_sha256":sha256_json_file(preparation_report),
        "code_sha256":{name:sha256_file(Path(__file__).with_name(name)) for name in CODE_DEPENDENCIES},
        "versions":{name:version(name) for name in ["numpy","scikit-learn","scipy","joblib"]},
        "python":platform.python_version(),"solver":settings["solver"],
    }

def train_fold(rows,manifest,protocol,settings,model_id,run_id,output_root,model_root,report_root,recipe_hash,embedding_lookup=None):
    validate_run_id(run_id)
    fold=manifest[0]["fold_id"]
    prediction_path=Path(output_root)/(model_id+"__"+fold+".csv")
    artifact_path=Path(model_root)/fold/(model_id+".joblib")
    report_path=Path(report_root)/(model_id+"__"+fold+".json")
    if report_path.exists() and prediction_path.exists() and artifact_path.exists():
        previous=json.loads(report_path.read_text())
        if previous["recipe_hash"]==recipe_hash and previous["prediction_sha256"]==sha256_file(prediction_path) and previous["artifact_sha256"]==sha256_file(artifact_path):
            print(f"Verified completed {model_id}/{fold}; skipping.",flush=True)
            return previous
        raise ValueError("Existing output has different provenance; use a new run ID.")
    index={row["row_id"]:row for row in rows}
    populations={}
    for role in sorted({item["role"] for item in manifest}):
        populations[role]=[index[item["row_id"]] for item in manifest if item["role"]==role]
    if "train" not in populations or "validation" not in populations:
        raise ValueError("Manifest lacks train/validation populations.")
    started=time.perf_counter()
    process=psutil.Process()
    sampled_rss=[process.memory_info().rss]
    train_rows,validation=populations["train"],populations["validation"]
    feature_model=ReviewModel(model_id,settings=settings)
    begin=time.perf_counter()
    train_embeddings=embedding_lookup.for_rows(train_rows) if embedding_lookup else None
    validation_embeddings=embedding_lookup.for_rows(validation) if embedding_lookup else None
    X_train=feature_model.prepare_features(train_rows,fit=True,embeddings=train_embeddings)
    X_validation=feature_model.prepare_features(validation,embeddings=validation_embeddings)
    preprocessing_seconds=time.perf_counter()-begin
    y_train,y_validation=labels(train_rows),labels(validation)
    sampled_rss.append(process.memory_info().rss)
    candidates=[]
    best=None
    for C in ([None] if model_id=="majority" else protocol["logreg_C_grid"]):
        model=copy.copy(feature_model)
        model.C=1.0 if C is None else float(C)
        begin=time.perf_counter()
        try:
            model.fit_features(X_train,y_train)
            scores=model.predict_features(X_validation)
            metrics=classification_metrics(y_validation,scores)
            candidate={"C":C,"validation_metrics":metrics,"fit_seconds":time.perf_counter()-begin,"converged":True}
            choice=(metrics["macro_f1"],-(C or 0))
            if best is None or choice>best[0]:
                best=(choice,model,scores)
        except RuntimeError as exc:
            candidate={"C":C,"fit_seconds":time.perf_counter()-begin,"converged":False,"error":str(exc)}
        candidates.append(candidate)
        sampled_rss.append(process.memory_info().rss)
    if best is None:
        raise RuntimeError("Every registered classifier candidate failed to converge.")
    _,model,validation_scores=best
    if model_id=="majority":
        selected={"threshold":1.01,"selected_on":"majority_control_retain_all"}
    else:
        selected=select_filter_threshold(y_validation,validation_scores,protocol["filtering"]["candidate_thresholds"],
                  protocol["filtering"]["validation_max_OR_exclusion"],role="validation")
    model.metadata={"run_id":run_id,"model_id":model_id,"fold_id":fold,"protocol_version":protocol["protocol_version"],
                    "recipe_hash":recipe_hash,"C":None if model_id=="majority" else model.C,
                    "threshold_selected":selected["threshold"],"training_categories":sorted({row["category"] for row in train_rows}),
                    "trained_population_sha256":hashlib.sha256("\n".join(sorted(row["row_id"] for row in train_rows)).encode()).hexdigest(),
                    "label_map":{"OR":0,"CG":1}}
    predictions=[]
    role_timing={}
    for role,population in populations.items():
        if role=="train":continue
        begin=time.perf_counter()
        if role=="validation":
            probabilities=validation_scores
        else:
            embeddings=embedding_lookup.for_rows(population) if embedding_lookup else None
            probabilities=model.predict_score(population,embeddings)
        role_timing[role]=time.perf_counter()-begin
        for row,probability in zip(population,probabilities):
            score=float(probability)
            predictions.append({
                "protocol_version":protocol["protocol_version"],"run_id":run_id,"model_id":model_id,
                "fold_id":fold,"role":role,"row_id":row["row_id"],"category":row["category"],"rating":row["rating"],
                "y_true":row["y"],"score_cg":score,"y_pred_05":int(score>=0.5),
                "threshold_selected":selected["threshold"],"excluded_selected":int(score>=selected["threshold"]),
            })
    sampled_rss.append(process.memory_info().rss)
    model.save(artifact_path)
    write_csv(prediction_path,predictions,PREDICTION_FIELDS)
    result={"run_id":run_id,"model_id":model_id,"fold_id":fold,"recipe_hash":recipe_hash,
        "protocol_version":protocol["protocol_version"],"counts":{role:len(population) for role,population in populations.items()},
        "feature_count":model.feature_count,"selected_C":model.metadata["C"],"threshold_selection":selected,
        "candidates":candidates,"preprocessing_seconds":preprocessing_seconds,"inference_seconds_by_role":role_timing,
        "total_fold_seconds":time.perf_counter()-started,"sampled_process_rss_max_mib":max(sampled_rss)/1024**2,
        "rss_note":"Point samples during the run; not a continuously measured peak.",
        "artifact_sha256":sha256_file(artifact_path),"prediction_sha256":sha256_file(prediction_path),
        "embedding_encoding_cost":"Shared frozen-cache construction recorded separately; not included in cached fold timings.",
        "test_metrics_used_for_selection":False}
    write_json(report_path,result)
    print(f"Completed {model_id}/{fold}: C={model.metadata['C']}, validation macro-F1={best[0][0]:.4f}, threshold={selected['threshold']}, {result['total_fold_seconds']:.1f}s.",flush=True)
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,default=ROOT/"configs/protocol.json")
    parser.add_argument("--settings",type=Path,default=ROOT/"configs/models.json")
    parser.add_argument("--processed",type=Path,default=ROOT/"data/processed/reviews.csv")
    parser.add_argument("--manifests",type=Path,default=ROOT/"data/processed/manifests")
    parser.add_argument("--preparation-report",type=Path,default=ROOT/"reports/data_preparation.json")
    parser.add_argument("--experiment",choices=["iid","loco","all"],default="iid")
    parser.add_argument("--model",choices=[*MODEL_IDS,"all"],default="all")
    parser.add_argument("--all-folds",action="store_true")
    parser.add_argument("--category")
    parser.add_argument("--run-id",default="reviewlens_v1_1_cpu")
    args=parser.parse_args()
    try:
        validate_run_id(args.run_id)
    except ValueError as exc:
        parser.error(str(exc))
    protocol,preparation=verify_prepared_artifacts(args.config,args.processed,args.manifests,args.preparation_report)
    settings=json.loads(args.settings.read_text())
    rows=read_processed(args.processed)
    manifest_paths=sorted(args.manifests.glob("*.csv"))
    if args.experiment=="iid":manifest_paths=[path for path in manifest_paths if path.stem=="iid"]
    if args.experiment=="loco":manifest_paths=[path for path in manifest_paths if path.stem.startswith("loco__")]
    if args.category:manifest_paths=[path for path in manifest_paths if path.stem=="loco__"+args.category]
    if args.experiment=="loco" and not (args.all_folds or args.category):
        parser.error("Choose --all-folds or --category for LOCO.")
    if not manifest_paths:raise ValueError("No matching prepared manifests.")
    models=list(MODEL_IDS) if args.model=="all" else [args.model]
    run_recipe=recipe(args.config,args.settings,args.preparation_report,settings)
    recipe_hash=hashlib.sha256(json.dumps(run_recipe,sort_keys=True).encode()).hexdigest()
    run_root=ROOT/"outputs/experiments"/args.run_id
    report_root=ROOT/"reports/runs"/args.run_id
    run_manifest=report_root/"run_manifest.json"
    if run_manifest.exists() and json.loads(run_manifest.read_text())["recipe_hash"]!=recipe_hash:
        raise ValueError("Run ID already belongs to a different code/configuration; choose a new ID.")
    write_json(run_manifest,{"run_id":args.run_id,"recipe_hash":recipe_hash,"recipe":run_recipe,
                            "status":"in_progress","models":models,"folds":[path.stem for path in manifest_paths]})
    lookup=None
    if "minilm_logreg" in models:
        from .embeddings import ensure_cache,EmbeddingLookup
        matrix,metadata=ensure_cache(rows,settings["embedding"],ROOT/".cache/embeddings",sha256_file(args.processed))
        lookup=EmbeddingLookup(rows,matrix)
        write_json(ROOT/"reports/embedding_cache.json",metadata)
    completed=[]
    with threadpool_limits(limits=settings["classifier_threads"]):
        for manifest_path in manifest_paths:
            with manifest_path.open(encoding="utf-8",newline="") as stream:
                manifest=list(csv.DictReader(stream))
            for model_id in models:
                completed.append(train_fold(rows,manifest,protocol,settings,model_id,args.run_id,run_root/"predictions",
                    ROOT/"models"/args.run_id,report_root,recipe_hash,lookup if model_id=="minilm_logreg" else None))
    write_json(run_manifest,{"run_id":args.run_id,"recipe_hash":recipe_hash,"recipe":run_recipe,
        "status":"completed_requested_scope","models":models,"folds":[path.stem for path in manifest_paths],
        "completed_model_folds":len(completed),"model_results_available":True})
    print(f"Completed {len(completed)} model/fold runs. Predictions: {run_root/'predictions'}",flush=True)

if __name__=="__main__":main()
