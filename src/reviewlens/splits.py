"""Deterministic stratified family-group splits and category quarantine."""
from collections import Counter, defaultdict
from .io import stable_seed

MANIFEST_FIELDS = ["protocol_version", "dataset_sha256", "fold_id", "row_id", "family_id", "role"]
QUARANTINE_FIELDS = ["fold_id", "row_id", "family_id", "reason"]

def assign_grouped(rows, roles, proportions, seed=42, fold_id="iid"):
    if len(roles) != len(proportions) or any(value <= 0 for value in proportions) or abs(sum(proportions) - 1) > 1e-9:
        raise ValueError("Positive split proportions must sum to one.")
    families = defaultdict(list)
    for row in rows:
        families[row["family_id"]].append(row)
    totals = Counter((row["category"], row["label"]) for row in rows)
    targets = {role: {key: total * prop for key, total in totals.items()} for role, prop in zip(roles, proportions)}
    assigned = {role: Counter() for role in roles}
    result = {}
    order = sorted(families, key=lambda family: (-len(families[family]), stable_seed(seed, fold_id, family)))
    for family in order:
        counts = Counter((row["category"], row["label"]) for row in families[family])
        def cost(role):
            return sum(((assigned[role][key] + number - targets[role][key])**2 - (assigned[role][key] - targets[role][key])**2) / targets[role][key] for key, number in counts.items())
        role = min(roles, key=lambda name: (cost(name), roles.index(name)))
        for row in families[family]:
            result[row["row_id"]] = role
        assigned[role].update(counts)
    return result

def validate_manifest(rows, assignments, target_category=None):
    index = {row["row_id"]: row for row in rows}
    if len(index) != len(rows) or not set(assignments).issubset(index):
        raise ValueError("Unknown or duplicate row identity.")
    family_roles = defaultdict(set)
    for row_id, role in assignments.items():
        row = index[row_id]
        family_roles[row["family_id"]].add(role)
        if target_category:
            if (row["category"] == target_category) != (role == "target_test"):
                raise ValueError("Held-out category leaked into a source role or target role has source data.")
    if any(len(roles) > 1 for roles in family_roles.values()):
        raise ValueError("A near-duplicate family crosses split roles.")

def build_manifests(rows, protocol):
    version, digest = protocol["protocol_version"], protocol["dataset"]["sha256"]
    seed = protocol["seed"]
    output, summaries, quarantined = {}, [], []
    iid = protocol["iid_split"]
    assignments = assign_grouped(rows, ["train", "validation", "test"], [iid["train"], iid["validation"], iid["test"]], seed)
    folds = [("iid", None, assignments, [])]
    for category in sorted({row["category"] for row in rows}):
        target = [row for row in rows if row["category"] == category]
        target_families = {row["family_id"] for row in target}
        source = [row for row in rows if row["category"] != category and row["family_id"] not in target_families]
        removed = [row for row in rows if row["category"] != category and row["family_id"] in target_families]
        fold_id = "loco__" + category
        assignments = assign_grouped(source, ["train", "validation", "source_control_test"], protocol["category_shift"]["source_split"], seed, fold_id)
        assignments.update({row["row_id"]: "target_test" for row in target})
        folds.append((fold_id, category, assignments, removed))
    for fold_id, category, assignments, removed in folds:
        validate_manifest(rows, assignments, category)
        expected_ids = {row["row_id"] for row in rows} - {row["row_id"] for row in removed}
        if set(assignments) != expected_ids:
            raise ValueError("Manifest coverage differs from expected rows.")
        manifest = [{"protocol_version": version, "dataset_sha256": digest, "fold_id": fold_id, "row_id": row_id, "family_id": next_family, "role": assignments[row_id]} for row_id, next_family in sorted((row["row_id"], row["family_id"]) for row in rows if row["row_id"] in assignments)]
        output[fold_id] = manifest
        supports = defaultdict(Counter)
        for row in rows:
            if row["row_id"] in assignments:
                role = assignments[row["row_id"]]
                supports[role][row["label"]] += 1
        summaries.append({
            "fold_id": fold_id, "target_category": category,
            "roles": {role: {"n": sum(counts.values()), "labels": dict(sorted(counts.items()))} for role, counts in sorted(supports.items())},
            "quarantined_source_rows": len(removed),
            "family_overlap_across_roles": 0,
        })
        quarantined.extend({"fold_id": fold_id, "row_id": row["row_id"], "family_id": row["family_id"], "reason": "source family also appears in held-out target category"} for row in removed)
    return output, summaries, quarantined
