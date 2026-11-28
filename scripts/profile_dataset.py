"""Validate the benchmark and write aggregate metadata without publishing review text."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
COLUMNS = ["category", "rating", "label", "text_"]

def normalize(text):
    return re.sub(r"\s+", " ", text.strip().casefold())

def profile(path):
    labels, categories, ratings = Counter(), Counter(), Counter()
    rating_labels = defaultdict(Counter)
    exact = set()
    normalized = defaultdict(set)
    duplicate_metadata = defaultdict(set)
    count = missing = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != COLUMNS:
            raise ValueError("Unexpected columns: "+repr(reader.fieldnames))
        for number, row in enumerate(reader, 2):
            if None in row or any(row[column] is None for column in COLUMNS):
                raise ValueError(f"Malformed CSV row {number}")
            count += 1
            if row["label"] not in {"OR", "CG"}:
                raise ValueError(f"Invalid label at row {number}")
            try:
                value = float(row["rating"])
            except (ValueError, TypeError) as exc:
                raise ValueError(f"Invalid rating at row {number}") from exc
            if value not in {1,2,3,4,5}:
                raise ValueError(f"Invalid star rating at row {number}")
            if not row["category"].strip():
                raise ValueError(f"Empty category at row {number}")
            key = normalize(row["text_"])
            if not key:
                missing += 1
            labels[row["label"]] += 1
            categories[row["category"]] += 1
            ratings[str(int(value))] += 1
            rating_labels[str(int(value))][row["label"]] += 1
            exact.add(row["text_"])
            normalized[key].add(row["label"])
            duplicate_metadata[key].add((row["category"], int(value)))
    conflicts = sum(len(values)>1 for values in normalized.values())
    if conflicts:
        raise ValueError(f"Found {conflicts} conflicting normalized-text class labels")
    if missing:
        raise ValueError(f"Found {missing} empty review texts")
    return {
        "source_url": "https://osf.io/download/3vds7/",
        "source_file": path.name,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "columns": COLUMNS,
        "raw_rows": count,
        "labels": dict(sorted(labels.items())),
        "categories": dict(sorted(categories.items())),
        "ratings": dict(sorted(ratings.items())),
        "rating_by_label": {k:dict(sorted(v.items())) for k,v in sorted(rating_labels.items())},
        "missing_text": missing,
        "exact_duplicate_text_rows": count-len(exact),
        "normalized_duplicate_text_rows": count-len(normalized),
        "normalized_unique_rows": len(normalized),
        "conflicting_normalized_text_labels": conflicts,
        "normalized_texts_with_multiple_category_or_rating_values": sum(len(v)>1 for v in duplicate_metadata.values()),
        "normalization": "Unicode casefold, strip, collapse whitespace",
        "contains_product_ids": False,
        "interpretation": "Dataset facts only. OR/CG are source labels; no model performance has been measured."
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT/"data/raw/fake_reviews_dataset.csv")
    parser.add_argument("--output", type=Path, default=ROOT/"reports/data_profile.json")
    args = parser.parse_args()
    result = profile(args.input)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    print(json.dumps({"rows":result["raw_rows"],"unique_normalized":result["normalized_unique_rows"],"output":str(args.output)}, indent=2))

if __name__ == "__main__":
    main()
