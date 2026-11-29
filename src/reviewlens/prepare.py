"""Run Shiva's data validation, near-duplicate audit, and candidate split pipeline."""
import argparse
import json
from pathlib import Path
from .data import load_and_deduplicate, ROW_FIELDS, DUPLICATE_FIELDS
from .duplicates import detect_families, EDGE_FIELDS
from .splits import build_manifests, MANIFEST_FIELDS, QUARANTINE_FIELDS
from .io import ROOT, write_csv, write_json, sha256_file

def run(config_path, output_dir, report_path, progress=print):
    config_path, output_dir = Path(config_path), Path(output_dir)
    protocol = json.loads(config_path.read_text(encoding="utf-8"))
    raw_path = Path(protocol["dataset"]["path"])
    if not raw_path.is_absolute():
        raw_path = ROOT / raw_path
    rows, duplicates, audit = load_and_deduplicate(raw_path, protocol["dataset"]["sha256"])
    if audit["raw_rows"] != protocol["dataset"]["expected_raw_rows"]:
        raise ValueError("Raw row count changed.")
    if len(duplicates) != protocol["dataset"]["expected_normalized_duplicates"]:
        raise ValueError("Normalized duplicate count changed.")
    if protocol["dataset"]["label_map"] != {"OR":0,"CG":1}:
        raise ValueError("Source-label mapping must remain OR=0, CG=1.")
    rule = protocol["near_duplicates"]
    if rule["shingle_width"] != 3:
        raise ValueError("This audited implementation uses word trigrams.")
    edges, near_audit = detect_families(rows, rule["threshold"], rule["min_tokens"], progress)
    manifests, summaries, quarantined = build_manifests(rows, protocol)
    files = {}
    def emit(relative, records, fields):
        destination = output_dir / relative
        write_csv(destination, records, fields)
        files[relative] = {"sha256": sha256_file(destination), "rows": len(records)}
    emit("reviews.csv", rows, ROW_FIELDS)
    emit("duplicate_audit.csv", duplicates, DUPLICATE_FIELDS)
    emit("near_duplicate_edges.csv", edges, EDGE_FIELDS)
    emit("quarantine.csv", quarantined, QUARANTINE_FIELDS)
    for fold_id, manifest in manifests.items():
        emit("manifests/" + fold_id + ".csv", manifest, MANIFEST_FIELDS)
    result = {
        "protocol_version": protocol["protocol_version"],
        "protocol_sha256": sha256_file(config_path),
        "status": "prepared_candidate_manifests_pending_Ashok_review",
        "model_results_available": False,
        "source": audit, "near_duplicates": near_audit,
        "folds": summaries, "artifacts": files,
        "code_hashes": {name: sha256_file(Path(__file__).with_name(name)) for name in ["data.py", "duplicates.py", "splits.py", "prepare.py", "io.py"]},
    }
    write_json(report_path, result)
    progress(f"Prepared {len(rows)} clean rows, {len(manifests)} manifests, {len(edges)} similarity edges.")
    return result

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/protocol.json")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "data/processed")
    parser.add_argument("--report", type=Path, default=ROOT / "reports/data_preparation.json")
    args = parser.parse_args()
    run(args.config, args.output_dir, args.report)

if __name__ == "__main__":
    main()
