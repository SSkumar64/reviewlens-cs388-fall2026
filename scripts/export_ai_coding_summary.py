"""Export aggregate AI results without review text, notes or case-level labels."""
import csv
import json
from pathlib import Path
from reviewlens.io import ROOT,sha256_file,write_json

directory=ROOT/"outputs/human_coding_20261130/ai_assisted"
receipt=json.loads((directory/"AI_LABELING_PROVENANCE.json").read_text())
assert receipt["cases"]==40 and receipt["annotation_origin"]=="ai"
assert sha256_file(ROOT/"scripts/label_ai_reviews.py")==receipt["runner_sha256"]
assert sha256_file(directory/"Shiva_40_cases_AI_assisted.csv")==receipt["csv_sha256"]
with (directory/"Shiva_40_cases_AI_assisted.csv").open(encoding="utf-8",newline="") as stream:rows=list(csv.DictReader(stream))
assert len(rows)==40 and all(row["annotation_origin"]=="ai" for row in rows)
counts={tag:sum(tag in row["tags"].split(";") for row in rows) for tag in receipt["tag_counts"]}
assert counts==receipt["tag_counts"]
result={**receipt,
        "method":"Local Ollama structured annotation with source-excerpt validation/correction and deterministic length/truncation checks.",
        "sample":"40 errors, two per model/category stratum, fixed before annotation; multi-label counts are descriptive of this selected sample.",
        "independent_human_labels_used_in_this_run":0,
        "case_level_labels":"Private until Ashok completes independent coding; no per-case AI tags, notes or excerpts are in this aggregate file.",
        "reproduction_script":"scripts/label_ai_reviews.py",
        "aggregate_export_script":"scripts/export_ai_coding_summary.py",
        "human_ai_agreement_status":"Not computed; requires Ashok's independently completed 20-case CSV and a distinct human-AI analysis mode."}
assert not any(key in result for key in ["text","notes","case_tags","evidence","responses"])
write_json(ROOT/"reports/ai_assisted_coding.json",result)
print("Exported 40-case aggregate counts/provenance only; runner hash and private CSV match the completed run.")
