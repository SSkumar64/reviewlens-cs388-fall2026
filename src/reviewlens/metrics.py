"""CG-oriented metrics, validation-only thresholds, and paired family bootstrap."""
from collections import defaultdict
import numpy as np
from sklearn.metrics import average_precision_score, roc_auc_score

def validate_scores(y_true, scores):
    y = np.asarray(y_true, dtype=float)
    scores = np.asarray(scores, dtype=float)
    if y.ndim != 1 or scores.ndim != 1 or len(y) != len(scores) or not len(y):
        raise ValueError("Labels and scores must be nonempty equal-length one-dimensional arrays.")
    if not np.all(np.isin(y, [0, 1])):
        raise ValueError("Binary source labels must be 0=OR or 1=CG.")
    if not np.all(np.isfinite(scores)) or np.any((scores < 0) | (scores > 1)):
        raise ValueError("CG scores must be finite probabilities in [0,1].")
    return y.astype(int), scores

def check_threshold(threshold):
    threshold = float(threshold)
    if not np.isfinite(threshold) or not 0 <= threshold <= 1.01:
        raise ValueError("Threshold must be finite in [0,1.01].")
    return threshold

def ratio(numerator, denominator):
    return float(numerator / denominator) if denominator else None

def _counts(y, scores, threshold):
    predicted = scores >= threshold
    return (int(np.sum((y == 1) & predicted)), int(np.sum((y == 0) & predicted)),
            int(np.sum((y == 0) & ~predicted)), int(np.sum((y == 1) & ~predicted)))

def classification_metrics(y_true, scores, threshold=0.5):
    y, scores = validate_scores(y_true, scores)
    threshold = check_threshold(threshold)
    tp, fp, tn, fn = _counts(y, scores, threshold)
    f1_cg = ratio(2 * tp, 2 * tp + fp + fn)
    f1_or = ratio(2 * tn, 2 * tn + fp + fn)
    recalls = [value for value in [ratio(tp, tp + fn), ratio(tn, tn + fp)] if value is not None]
    return {
        "n": len(y), "n_or": tn + fp, "n_cg": tp + fn,
        "threshold": threshold, "tp": tp, "fp": fp, "tn": tn, "fn": fn,
        "accuracy": (tp + tn) / len(y), "balanced_accuracy": float(np.mean(recalls)),
        "precision_cg": ratio(tp, tp + fp), "recall_cg": ratio(tp, tp + fn),
        "f1_cg": f1_cg,
        "macro_f1": ((f1_cg or 0.0) + (f1_or or 0.0)) / 2,
        "auroc": float(roc_auc_score(y, scores)) if len(np.unique(y)) == 2 else None,
        "auprc": float(average_precision_score(y, scores)) if np.any(y == 1) else None,
        "brier_score": float(np.mean((scores - y) ** 2)),
        "undefined_policy": "null for undefined ratios/ranking; fixed two-label macro-F1 uses zero for undefined class F1",
    }

def filtering_metrics(y_true, scores, threshold):
    y, scores = validate_scores(y_true, scores)
    threshold = check_threshold(threshold)
    excluded = scores >= threshold
    n_or, n_cg = int(np.sum(y == 0)), int(np.sum(y == 1))
    removed_or, removed_cg = int(np.sum(excluded & (y == 0))), int(np.sum(excluded & (y == 1)))
    retained = int(np.sum(~excluded))
    return {
        "threshold": threshold, "n": len(y), "n_or": n_or, "n_cg": n_cg,
        "n_retained": retained, "n_or_removed": removed_or, "n_cg_removed": removed_cg,
        "or_exclusion_rate": ratio(removed_or, n_or),
        "cg_removal_rate": ratio(removed_cg, n_cg),
        "coverage": retained / len(y),
        "retained_or_fraction": ratio(n_or - removed_or, retained),
    }

def select_filter_threshold(y_true, scores, candidates=None, max_or_exclusion=0.05, *, role):
    if role != "validation":
        raise ValueError("Threshold selection requires role='validation'; test selection is prohibited.")
    y, scores = validate_scores(y_true, scores)
    if set(y) != {0, 1}:
        raise ValueError("Threshold selection needs both OR and CG validation support.")
    if not 0 <= max_or_exclusion <= 1:
        raise ValueError("OR exclusion limit must lie in [0,1].")
    candidates = candidates if candidates is not None else [index / 20 for index in range(1,20)] + [1.01]
    candidates = sorted({check_threshold(value) for value in candidates} | {1.01})
    feasible = [filtering_metrics(y, scores, threshold) for threshold in candidates]
    feasible = [value for value in feasible if value["or_exclusion_rate"] <= max_or_exclusion]
    chosen = max(feasible, key=lambda value: (value["cg_removal_rate"], value["threshold"]))
    return {**chosen, "selected_on": "validation", "max_or_exclusion": max_or_exclusion}

def length_cutpoints(training_rows):
    if not training_rows:
        raise ValueError("Length cutpoints require training rows.")
    return np.quantile([row["n_words"] for row in training_rows], [0.25, 0.5, 0.75]).tolist()

def subgroup_metrics(rows, scores, threshold, training_length_cutpoints=None):
    validate_scores([row["y"] for row in rows], scores)
    groups = defaultdict(list)
    for index, row in enumerate(rows):
        groups[("category", row["category"])].append(index)
        groups[("rating_group", "1-2" if row["rating"] <= 2 else "3" if row["rating"] == 3 else "4-5")].append(index)
        if training_length_cutpoints is not None:
            quartile = int(np.searchsorted(training_length_cutpoints, row["n_words"], side="right")) + 1
            groups[("training_length_quartile", str(quartile))].append(index)
    result = []
    scores = np.asarray(scores)
    y = np.asarray([row["y"] for row in rows])
    for (kind, name), indices in sorted(groups.items()):
        subset = np.asarray(indices)
        result.append({"kind": kind, "group": name,
                       "classification": classification_metrics(y[subset], scores[subset]),
                       "filtering": filtering_metrics(y[subset], scores[subset], threshold)})
    return result

def _bootstrap_value(y, scores, threshold, metric):
    tp, fp, tn, fn = _counts(y, scores, threshold)
    if metric == "f1_cg":
        return ratio(2 * tp, 2 * tp + fp + fn)
    if metric == "macro_f1":
        return ((ratio(2 * tp, 2 * tp + fp + fn) or 0) + (ratio(2 * tn, 2 * tn + fp + fn) or 0)) / 2
    if metric == "accuracy":
        return (tp + tn) / len(y)
    if metric == "or_exclusion_rate":
        return ratio(fp, fp + tn)
    raise ValueError("Unsupported bootstrap metric: " + metric)

def _paired_difference(y,a,b,threshold_a,threshold_b,metric,categories=None):
    if categories is None:
        first=_bootstrap_value(y,a,threshold_a,metric)
        second=_bootstrap_value(y,b,threshold_b,metric)
    else:
        pairs=[]
        for category in np.unique(categories):
            mask=categories==category
            first=_bootstrap_value(y[mask],a[mask],threshold_a,metric)
            second=_bootstrap_value(y[mask],b[mask],threshold_b,metric)
            if first is not None and second is not None:pairs.append((first,second))
        if not pairs:return None
        first=float(np.mean([pair[0] for pair in pairs]))
        second=float(np.mean([pair[1] for pair in pairs]))
    return second-first if first is not None and second is not None else None

def paired_bootstrap(rows, scores_a, scores_b, *, metric="f1_cg", threshold_a=0.5, threshold_b=0.5,
                     replicates=1000, seed=42, confidence=0.95, macro_category=False):
    y, a = validate_scores([row["y"] for row in rows], scores_a)
    _, b = validate_scores(y, scores_b)
    threshold_a, threshold_b = check_threshold(threshold_a), check_threshold(threshold_b)
    if replicates < 1 or not 0 < confidence < 1:
        raise ValueError("Invalid bootstrap replicate count/confidence.")
    categories = np.asarray([row["category"] for row in rows])
    families = defaultdict(list)
    for index, row in enumerate(rows):
        families[row["family_id"]].append(index)
    strata = defaultdict(list)
    for family in sorted(families):
        indices = np.asarray(families[family])
        key = (tuple(sorted(set(categories[indices]))), tuple(sorted(set(y[indices]))))
        strata[key].append(indices)
    ordered_strata = [strata[key] for key in sorted(strata)]
    rng = np.random.default_rng(seed)
    values = []
    def difference(indices):
        cats = categories[indices] if macro_category else None
        return _paired_difference(y[indices],a[indices],b[indices],threshold_a,threshold_b,metric,cats)
    estimate = difference(np.arange(len(y)))
    for _ in range(replicates):
        indices = np.concatenate([family_groups[index] for family_groups in ordered_strata for index in rng.integers(0,len(family_groups),size=len(family_groups))])
        value = difference(indices)
        if value is not None:
            values.append(value)
    alpha = (1 - confidence) / 2
    interval = np.quantile(values, [alpha, 1-alpha]).tolist() if values else [None, None]
    return {"metric": metric, "difference": "B minus A", "estimate": estimate,
            "ci_low": interval[0], "ci_high": interval[1], "confidence": confidence,
            "replicates": replicates, "valid_replicates": len(values), "seed": seed,
            "family_units": len(families), "macro_category": macro_category,
            "undefined_category_policy":"omit a category from both models if either metric is undefined" if macro_category else "require both model metrics defined",
            "scope": "paired family resampling within fixed category/label-signature strata"}
