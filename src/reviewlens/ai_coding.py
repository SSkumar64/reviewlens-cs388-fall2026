"""Publish validated aggregate AI annotations without private text or labels."""
from collections import Counter
import csv
import json
from .io import sha256_file, sha256_json_file


def validate_run(root, version=2):
    directory = root / "outputs/human_coding_20261130" / ("ai_assisted" if version == 1 else "ai_assisted_v2")
    runner = root / "scripts" / ("label_ai_reviews.py" if version == 1 else "label_ai_reviews_v2.py")
    csv_path = directory / ("Shiva_40_cases_AI_assisted.csv" if version == 1 else "ReviewLens_40_cases_AI_v2.csv")
    receipt = json.loads((directory / "AI_LABELING_PROVENANCE.json").read_text())
    if receipt["cases"] != 40 or receipt["annotation_origin"] != "ai" or receipt["human_agreement"] is not None:
        raise ValueError("Expected 40 AI cases with no human agreement claim.")
    if sha256_file(runner) != receipt["runner_sha256"] or sha256_file(csv_path) != receipt["csv_sha256"]:
        raise ValueError("Executed runner or completed annotation CSV changed.")
    manifest_path = root / "reports/human_coding_manifest.json"
    config_path = root / "configs/human_coding.json"
    manifest = json.loads(manifest_path.read_text())
    config = json.loads(config_path.read_text())
    if (sha256_file(manifest_path) != receipt["manifest_sha256"] or
            sha256_json_file(config_path) != receipt["codebook_sha256"] or
            config["source_pack_sha256"] != receipt["source_pack_sha256"] or
            sha256_file(root / "outputs/analysis/human_error_coding.csv") != receipt["source_pack_sha256"]):
        raise ValueError("Source pack, manifest or codebook changed.")
    with csv_path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if len(rows) != 40 or {r["case_id"] for r in rows} != set(manifest["primary_case_ids"]):
        raise ValueError("AI rows differ from the frozen sample.")
    counts = Counter()
    for row in rows:
        tags = row["tags"].split(";")
        if (row["reviewed"] != "ai_assisted" or row["annotation_origin"] != "ai" or
                row["annotation_model_digest"] != receipt["model_digest"] or not row["notes"].strip() or
                len(tags) != len(set(tags)) or not set(tags).issubset(config["tags"])):
            raise ValueError("Invalid AI annotation row.")
        if ("short_text" in tags) != (len(row["text"].split()) < 30):
            raise ValueError("Mechanical short-text rule mismatch.")
        if version == 2:
            if any(row[key] not in {"True", "False"} for key in ["visible_source_cutoff", "verified_input_truncation"]):
                raise ValueError("Invalid truncation subtype flag.")
            visible = row["visible_source_cutoff"] == "True"
            limited = row["verified_input_truncation"] == "True"
            measured = row["model_id"] == "minilm_logreg" and int(row["minilm_input_tokens"]) > receipt["tokenizer"]["limit"]
            if limited != measured or ("truncation" in tags) != (visible or limited):
                raise ValueError("Truncation union or model-input rule mismatch.")
        counts.update(tags)
    if {tag: counts[tag] for tag in config["tags"]} != {tag: receipt["tag_counts"].get(tag, 0) for tag in config["tags"]}:
        raise ValueError("Tag counts do not match the private CSV.")
    if version == 2:
        observed = {"visible_source_cutoff": sum(r["visible_source_cutoff"] == "True" for r in rows),
            "verified_minilm_input_limit": sum(r["verified_input_truncation"] == "True" for r in rows),
            "both": sum(r["visible_source_cutoff"] == r["verified_input_truncation"] == "True" for r in rows)}
        if observed != receipt["truncation_subtypes"]:
            raise ValueError("Truncation subtype counts do not match.")
    return receipt


def latex_fragment(receipt):
    labels = {"generic_language": "Generic language", "detailed_experience": "Detailed experience",
        "short_text": "Short text", "truncation": "Source/input truncation", "mixed_sentiment": "Mixed sentiment",
        "repeated_wording": "Repeated wording", "lexical_style": "Lexical style", "other_unclear": "Other/unclear"}
    rows = "\n".join(f"{name} & {receipt['tag_counts'][tag]}\\\\" for tag, name in labels.items())
    sub = receipt["truncation_subtypes"]
    return (r"\paragraph{AI-assisted qualitative coding.}" + "\n" +
        "A fixed stratified sample contains 40 errors, two per model/category. We applied the eight-tag codebook using local "
        r"\texttt{qwen3.5-coder:latest} (temperature 0, seed 42). The annotator received review text without source labels or classifier outputs. "
        "Multiple tags could apply. We checked evidence against source segments, counted short texts mechanically, and verified MiniLM token limits with the pinned tokenizer. "
        "Evidence alignment does not validate semantic judgments.\n\n" +
        r"\begin{table}[h]" + "\n" + r"\centering" + "\n" +
        r"\caption{Exploratory AI-assigned tags in 40 selected errors. Counts overlap and do not estimate population prevalence.}" + "\n" +
        r"\begin{tabular}{lr}" + "\n" + r"\toprule" + "\nPattern & Cases\\\\\n" + r"\midrule" + "\n" + rows + "\n" +
        r"\bottomrule" + "\n" + r"\end{tabular}" + "\n" + r"\end{table}" + "\n\n" +
        f"Truncation includes {sub['visible_source_cutoff']} visibly cut-off source texts and {sub['verified_minilm_input_limit']} verified encoder-limit case" + ("s" if sub['verified_minilm_input_limit'] != 1 else "") + ", " +
        f"with {sub['both']} overlap. A first AI run omitted visible cutoffs; after receiving a discrepant 20-case sheet, we corrected that implementation and reran all 40 cases. "
        "The supplied sheet never entered the rerun prompts or served as a matching target. Its authorship and independence are unconfirmed, so we report no human agreement. "
        "Both runs remain preserved. These descriptions motivate hypotheses about incomplete text and mixed evaluative cues, not causal explanations of the classifiers.\n")
