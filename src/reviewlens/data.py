"""Validate source rows and preserve exact-duplicate provenance."""
import csv
import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path
from .io import sha256_file

RAW_COLUMNS = ["category", "rating", "label", "text_"]
ROW_FIELDS = ["row_id", "family_id", "text", "category", "rating", "label", "y", "raw_row_number", "n_words"]
DUPLICATE_FIELDS = ["row_id", "kept_raw_row_number", "dropped_raw_row_number", "kept_category", "dropped_category", "kept_rating", "dropped_rating"]

def normalize_text(text):
    return re.sub(r"\s+", " ", text.strip().casefold())

def tokens(text):
    return re.findall(r"\b\w+\b", text.casefold(), flags=re.UNICODE)

def load_and_deduplicate(path, expected_sha256=None):
    path = Path(path)
    digest = sha256_file(path)
    if expected_sha256 and digest != expected_sha256:
        raise ValueError("Raw dataset checksum does not match the registered source.")
    kept, duplicates = {}, []
    raw_labels, raw_categories = Counter(), Counter()
    metadata = defaultdict(set)
    raw_count = 0
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != RAW_COLUMNS:
            raise ValueError(f"Expected columns {RAW_COLUMNS}; received {reader.fieldnames}.")
        for number, raw in enumerate(reader, 2):
            if None in raw or any(raw[key] is None for key in RAW_COLUMNS):
                raise ValueError(f"Malformed CSV row {number}.")
            label, category, text = raw["label"], raw["category"], raw["text_"]
            if label not in {"OR", "CG"}:
                raise ValueError(f"Invalid label at raw row {number}.")
            if not category.strip():
                raise ValueError(f"Empty category at raw row {number}.")
            try:
                numeric_rating = float(raw["rating"])
            except (ValueError, TypeError) as exc:
                raise ValueError(f"Invalid rating at raw row {number}.") from exc
            if numeric_rating not in {1, 2, 3, 4, 5}:
                raise ValueError(f"Rating outside 1–5 at raw row {number}.")
            normalized = normalize_text(text)
            if not normalized:
                raise ValueError(f"Empty text at raw row {number}.")
            row_id = hashlib.sha256(normalized.encode("utf-8")).hexdigest()
            rating = int(numeric_rating)
            raw_count += 1
            raw_labels[label] += 1
            raw_categories[category] += 1
            metadata[row_id].add((category, rating))
            if row_id in kept:
                original = kept[row_id]
                if normalize_text(original["text"]) != normalized:
                    raise ValueError("SHA-256 identity collision.")
                if original["label"] != label:
                    raise ValueError(f"Conflicting class labels for normalized duplicate at row {number}.")
                duplicates.append({
                    "row_id": row_id,
                    "kept_raw_row_number": original["raw_row_number"],
                    "dropped_raw_row_number": number,
                    "kept_category": original["category"], "dropped_category": category,
                    "kept_rating": original["rating"], "dropped_rating": rating,
                })
                continue
            kept[row_id] = {
                "row_id": row_id, "family_id": "", "text": text,
                "category": category, "rating": rating, "label": label,
                "y": int(label == "CG"), "raw_row_number": number,
                "n_words": len(tokens(text)),
            }
    rows = list(kept.values())
    audit = {
        "dataset_sha256": digest, "raw_rows": raw_count,
        "raw_labels": dict(sorted(raw_labels.items())),
        "raw_categories": dict(sorted(raw_categories.items())),
        "normalized_duplicate_rows_removed": len(duplicates),
        "normalized_duplicate_metadata_groups": sum(len(value) > 1 for value in metadata.values()),
        "clean_rows": len(rows),
        "clean_labels": dict(sorted(Counter(row["label"] for row in rows).items())),
        "clean_categories": dict(sorted(Counter(row["category"] for row in rows).items())),
        "identity_rule": "SHA-256 of Unicode casefolded, stripped, whitespace-collapsed text",
        "duplicate_rule": "keep first raw row; retain full metadata audit; stop on conflicting class labels",
    }
    return rows, duplicates, audit
