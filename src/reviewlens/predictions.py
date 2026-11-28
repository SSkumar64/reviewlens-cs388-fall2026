"""Validate Ashok's predictions against prepared identities, roles, and thresholds."""
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np
from .metrics import validate_scores, check_threshold, select_filter_threshold

REQUIRED_FIELDS = {"protocol_version","run_id","model_id","fold_id","role","row_id","category","rating","y_true","score_cg","y_pred_05","threshold_selected","excluded_selected"}

def _binary(value):
    if str(value).lower() in {"true", "1", "1.0"}:
        return 1
    if str(value).lower() in {"false", "0", "0.0"}:
        return 0
    raise ValueError("Expected a binary label/boolean.")

def load_predictions(paths, processed_rows, manifest_dir, protocol):
    index = {row["row_id"]: row for row in processed_rows}
    if len(index) != len(processed_rows):
        raise ValueError("Duplicate prepared IDs.")
    manifests = {}
    groups = defaultdict(list)
    seen = set()
    for file in sorted(map(Path, paths)):
        with file.open(encoding="utf-8-sig", newline="") as stream:
            reader = csv.DictReader(stream)
            if not REQUIRED_FIELDS.issubset(reader.fieldnames or []):
                raise ValueError(f"Prediction contract fields missing in {file.name}.")
            for raw in reader:
                if raw["protocol_version"] != protocol["protocol_version"]:
                    raise ValueError("Prediction protocol version differs from prepared protocol.")
                fold = raw["fold_id"]
                if fold not in manifests:
                    if fold != "iid" and not fold.startswith("loco__"):
                        raise ValueError("Unknown fold ID.")
                    if "/" in fold or "\\" in fold or ".." in fold:
                        raise ValueError("Invalid fold ID.")
                    manifest_file = Path(manifest_dir) / (fold + ".csv")
                    with manifest_file.open(encoding="utf-8", newline="") as manifest_stream:
                        manifest_rows = list(csv.DictReader(manifest_stream))
                    if any(row["dataset_sha256"] != protocol["dataset"]["sha256"] or row["protocol_version"] != protocol["protocol_version"] or row["fold_id"] != fold for row in manifest_rows):
                        raise ValueError("Manifest provenance mismatch.")
                    manifests[fold] = {row["row_id"]: row["role"] for row in manifest_rows}
                    if len(manifests[fold]) != len(manifest_rows):
                        raise ValueError("Duplicate row in manifest.")
                row_id = raw["row_id"]
                if row_id not in index or manifests[fold].get(row_id) != raw["role"]:
                    raise ValueError("Unknown row or prediction role does not match frozen manifest.")
                source = index[row_id]
                if raw["category"] != source["category"] or float(raw["rating"]) != source["rating"] or _binary(raw["y_true"]) != source["y"]:
                    raise ValueError("Prediction metadata/labels differ from prepared rows.")
                score, threshold = float(raw["score_cg"]), check_threshold(raw["threshold_selected"])
                validate_scores([source["y"]],[score])
                if _binary(raw["y_pred_05"]) != int(score >= 0.5) or _binary(raw["excluded_selected"]) != int(score >= threshold):
                    raise ValueError("Prediction/filter decision contradicts its score.")
                key = (raw["run_id"],raw["model_id"],fold,raw["role"])
                if not key[0] or not key[1]:
                    raise ValueError("Empty run/model ID.")
                if (*key,row_id) in seen:
                    raise ValueError("Duplicate prediction key; cannot double-count reviews.")
                seen.add((*key,row_id))
                groups[key].append({**source,"score_cg":score,"threshold_selected":threshold})
    if not groups:
        raise ValueError("No predictions were provided.")
    for key, rows in groups.items():
        rows.sort(key=lambda row: row["row_id"])
        expected = {row_id for row_id,role in manifests[key[2]].items() if role == key[3]}
        if {row["row_id"] for row in rows} != expected:
            raise ValueError("Prediction group is incomplete for the declared manifest role.")
        if len({row["threshold_selected"] for row in rows}) != 1:
            raise ValueError("Selected threshold varies inside a model/fold role.")
    for key, rows in groups.items():
        if key[1] == "majority":
            continue
        validation = groups.get((*key[:3],"validation"))
        if not validation:
            raise ValueError("Validation predictions are required to verify threshold provenance.")
        choice = select_filter_threshold([row["y"] for row in validation],[row["score_cg"] for row in validation],
                    protocol["filtering"]["candidate_thresholds"],protocol["filtering"]["validation_max_OR_exclusion"],role="validation")
        if not np.isclose(rows[0]["threshold_selected"],choice["threshold"],atol=1e-12,rtol=0):
            raise ValueError("Threshold does not match the registered validation-only selection rule.")
    return dict(groups)

def prediction_paths(path):
    path = Path(path)
    return sorted(path.glob("*.csv")) if path.is_dir() else [path]
