"""Shared category-matched batches and honest rating-filter controls."""
from collections import defaultdict
import numpy as np
from .io import stable_seed
from .metrics import check_threshold

SIMULATION_FIELDS = ["simulation_id","category","direction","replicate","reference_seed","n_or_reference","n_cg_added","actual_contamination_fraction","model_id","threshold_policy","threshold","n_retained","n_or_removed","n_cg_removed","reference_mean","raw_mean","filtered_mean","absolute_error","all_filtered","random_draws"]

def build_batches(rows, config, seed=42):
    reference_n = config["reference_OR_reviews"]
    counts = sorted(set(config["added_CG_counts"]))
    if reference_n <= 0 or any(count < 0 for count in counts):
        raise ValueError("Reference size must be positive and injection counts nonnegative.")
    categories = sorted({row["category"] for row in rows})
    index = {row["row_id"]:row for row in rows}
    if len(index) != len(rows):
        raise ValueError("Duplicate row IDs in simulation source.")
    batches = []
    for category in categories:
        eligible = [row for row in rows if row["category"] == category]
        originals = sorted(row["row_id"] for row in eligible if row["y"] == 0)
        generated = {direction: sorted(row["row_id"] for row in eligible if row["y"] == 1 and row["rating"] in stars) for direction,stars in config["directions"].items()}
        if len(originals) < reference_n or any(len(pool)<max(counts) for pool in generated.values()):
            raise ValueError(f"Insufficient eligible reviews in {category}; do not silently change batch sizes.")
        for replicate in range(config["replicates_per_category_condition"]):
            reference_seed = stable_seed(seed,category,replicate,"reference")
            rng = np.random.default_rng(reference_seed)
            reference = [str(value) for value in rng.choice(originals,size=reference_n,replace=False)]
            injections = {}
            for direction,pool in sorted(generated.items()):
                direction_rng = np.random.default_rng(stable_seed(seed,category,replicate,direction))
                injections[direction] = [str(value) for value in direction_rng.choice(pool,size=max(counts),replace=False)]
            for count in counts:
                directions = ["none"] if count == 0 else sorted(config["directions"])
                for direction in directions:
                    added = [] if count == 0 else injections[direction][:count]
                    batches.append({
                        "simulation_id":f"{category}__r{replicate:03d}__{direction}__m{count}",
                        "category":category,"direction":direction,"replicate":replicate,
                        "reference_seed":reference_seed,"reference_ids":reference,"injection_ids":added,
                        "n_or_reference":reference_n,"n_cg_added":count,
                        "actual_contamination_fraction":count/(reference_n+count),
                    })
    return batches

def apply_filter(batch, row_index, *, model_id, policy, threshold=None, scores=None, keep=None, random_draws=1):
    ids = batch["reference_ids"] + batch["injection_ids"]
    if len(ids) != len(set(ids)):
        raise ValueError("A simulation batch contains repeated row IDs.")
    rows = [row_index[row_id] for row_id in ids]
    if any(row["y"] != 0 for row in rows[:len(batch["reference_ids"])]) or any(row["y"] != 1 for row in rows[len(batch["reference_ids"]):]):
        raise ValueError("Reference/injection source labels are inconsistent.")
    if any(row["category"] != batch["category"] for row in rows):
        raise ValueError("Simulation mixed categories.")
    ratings = np.asarray([row["rating"] for row in rows],dtype=float)
    y = np.asarray([row["y"] for row in rows],dtype=int)
    if keep is None:
        threshold = check_threshold(threshold)
        probabilities = np.asarray([scores[row_id] for row_id in ids],dtype=float)
        if not np.all(np.isfinite(probabilities)) or np.any((probabilities<0)|(probabilities>1)):
            raise ValueError("Invalid simulation CG scores.")
        keep = probabilities < threshold
    else:
        keep = np.asarray(keep,dtype=bool)
        if keep.shape != ratings.shape:
            raise ValueError("Retained mask does not match batch size.")
    retained = int(np.sum(keep))
    reference_mean = float(np.mean(ratings[:len(batch["reference_ids"])]))
    filtered_mean = float(np.mean(ratings[keep])) if retained else None
    return {
        **{key:batch[key] for key in ["simulation_id","category","direction","replicate","n_or_reference","n_cg_added","actual_contamination_fraction"]},
        "model_id":model_id,"threshold_policy":policy,"threshold":threshold,
        "n_retained":retained,"n_or_removed":int(np.sum(~keep & (y==0))),
        "n_cg_removed":int(np.sum(~keep & (y==1))),
        "reference_mean":reference_mean,"raw_mean":float(np.mean(ratings)),
        "filtered_mean":filtered_mean,
        "absolute_error":abs(filtered_mean-reference_mean) if retained else None,
        "all_filtered":retained==0,"random_draws":random_draws,
    }

def evaluate_batch(batch,row_index,model_specs,*,random_draws=20,seed=42):
    if random_draws < 1:
        raise ValueError("At least one matched random draw is required.")
    ids=batch["reference_ids"]+batch["injection_ids"]
    baseline=apply_filter(batch,row_index,model_id="none",policy="retain_all",keep=np.ones(len(ids),dtype=bool))
    oracle=apply_filter(batch,row_index,model_id="oracle",policy="remove_CG",keep=[row_index[row_id]["y"]==0 for row_id in ids])
    results=[baseline,oracle]
    for spec in model_specs:
        for policy,threshold in [("fixed",0.5),("selected",spec["threshold"])]:
            actual=apply_filter(batch,row_index,model_id=spec["model_id"],policy=policy,threshold=threshold,scores=spec["scores"])
            results.append(actual)
            rng=np.random.default_rng(stable_seed(seed,batch["simulation_id"],spec["model_id"],policy,"matched_random"))
            controls=[]
            for _ in range(random_draws):
                keep=np.zeros(len(ids),dtype=bool)
                keep[rng.choice(len(ids),size=actual["n_retained"],replace=False)]=True
                controls.append(apply_filter(batch,row_index,model_id="random_matched__"+spec["model_id"],policy=policy,keep=keep))
            averaged=dict(controls[0])
            for field in ["n_or_removed","n_cg_removed","filtered_mean","absolute_error"]:
                values=[item[field] for item in controls if item[field] is not None]
                averaged[field]=float(np.mean(values)) if values else None
            averaged["threshold"]=threshold
            averaged["random_draws"]=random_draws
            # Average per-draw absolute errors, not the error of the average mean.
            results.append(averaged)
    return results

def summarize_results(results,replicates=1000,seed=42):
    grouped=defaultdict(list)
    baseline={row["simulation_id"]:row["absolute_error"] for row in results if row["model_id"]=="none"}
    for result in results:
        key=tuple(result[name] for name in ["model_id","threshold_policy","category","direction","n_cg_added"])
        grouped[key].append(result)
    summaries=[]
    for key,items in sorted(grouped.items()):
        values=[row["absolute_error"] for row in items if row["absolute_error"] is not None]
        improvements=[baseline[row["simulation_id"]]-row["absolute_error"] for row in items if row["absolute_error"] is not None]
        rng=np.random.default_rng(stable_seed(seed,*key))
        bootstrap=[float(np.mean(rng.choice(improvements,size=len(improvements),replace=True))) for _ in range(replicates)] if improvements else []
        low,high=np.quantile(bootstrap,[0.025,0.975]).tolist() if bootstrap else [None,None]
        summaries.append({
            **dict(zip(["model_id","threshold_policy","category","direction","n_cg_added"],key)),
            "batches":len(items),"defined_rating_batches":len(values),
            "error_scope":"conditional on batches with at least one retained review",
            "mean_absolute_error":float(np.mean(values)) if values else None,
            "mean_coverage":float(np.mean([row["n_retained"]/(row["n_or_reference"]+row["n_cg_added"]) for row in items])),
            "all_filtered_frequency":float(np.mean([row["all_filtered"] for row in items])),
            "paired_improvement_over_no_filter":float(np.mean(improvements)) if improvements else None,
            "paired_improvement_ci_low":low,"paired_improvement_ci_high":high,
            "ci_scope":"defined-rating batch resampling conditional on shared/reused source reviews; not independent real products",
        })
    return summaries
