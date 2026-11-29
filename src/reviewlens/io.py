"""Deterministic artifact I/O."""
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def sha256_file(path):
    result = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            result.update(block)
    return result.hexdigest()

def sha256_json_file(path):
    """Hash JSON values independently of whitespace, key order, BOM, and newlines."""
    value = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    canonical = json.dumps(value, sort_keys=True, separators=(",", ":"),
                           ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def validate_run_id(run_id):
    """Require one portable directory name, never a parent/current directory."""
    allowed = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789._-"
    reserved = {"CON", "PRN", "AUX", "NUL",
                *(f"COM{i}" for i in range(1, 10)), *(f"LPT{i}" for i in range(1, 10))}
    if (not isinstance(run_id, str) or not run_id or run_id in {".", ".."}
            or run_id.endswith(".") or any(char not in allowed for char in run_id)
            or run_id.split(".", 1)[0].upper() in reserved):
        raise ValueError("Run ID must be one portable directory name using letters, digits, "
                         "dots, underscores, or hyphens; '.'/'..', trailing dots, "
                         "and reserved device names are prohibited.")
    return run_id


def stable_seed(*parts):
    return int(hashlib.sha256("\0".join(map(str, parts)).encode()).hexdigest()[:16], 16)

def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n",
                    encoding="utf-8", newline="\n")

def write_csv(path, rows, fields):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def read_processed(path):
    with Path(path).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    required = {"row_id", "family_id", "text", "category", "rating", "label", "y", "raw_row_number"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError("Processed data is empty or lacks the prepared row contract.")
    for row in rows:
        for name in ["rating", "y", "raw_row_number", "n_words"]:
            if name in row:
                row[name] = int(row[name])
    if len({row["row_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate row IDs in processed data.")
    return rows

def verify_prepared_artifacts(config_path, processed_path, manifest_dir, preparation_report):
    protocol = json.loads(Path(config_path).read_text(encoding="utf-8"))
    report = json.loads(Path(preparation_report).read_text(encoding="utf-8"))
    if report["protocol_sha256"] != sha256_file(config_path) or report["source"]["dataset_sha256"] != protocol["dataset"]["sha256"]:
        raise ValueError("Prepared artifacts belong to a different protocol or raw dataset. Re-run preparation.")
    expected = report["artifacts"]["reviews.csv"]["sha256"]
    if sha256_file(processed_path) != expected:
        raise ValueError("Processed rows differ from the audited preparation.")
    for relative, artifact in report["artifacts"].items():
        if relative.startswith("manifests/"):
            actual = Path(manifest_dir) / Path(relative).name
            if sha256_file(actual) != artifact["sha256"]:
                raise ValueError("Manifest checksum mismatch: " + actual.name)
    return protocol, report
