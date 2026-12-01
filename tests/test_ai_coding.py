"""Synthetic guards against publishing invalid AI evidence or human claims."""
import csv
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

from reviewlens.ai_coding import validate_run, latex_fragment
from reviewlens.io import sha256_file, sha256_json_file

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("ai_runner_v2", ROOT / "scripts/label_ai_reviews_v2.py")
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class AICodingTests(unittest.TestCase):
    def test_visible_cutoff_requires_source_ending(self):
        value = {"tags": ["truncation"], "notes": "Unfinished ending.",
                 "evidence": [{"tag": "truncation", "segment_id": 0}]}
        with self.assertRaises(ValueError):
            runner.validate_annotation(value, ["Complete beginning.", "Then the handle was"], {"truncation"})
        value["evidence"][0]["segment_id"] = 1
        self.assertEqual(runner.validate_annotation(value, ["Complete beginning.", "Then the handle was"], {"truncation"})[0]["quote"], "Then the handle was")

    def test_evidence_cannot_be_missing_or_invented(self):
        for evidence in [[], [{"tag": "generic_language", "segment_id": 9}], [{"tag": "generic_language", "segment_id": True}]]:
            with self.subTest(evidence=evidence), self.assertRaises(ValueError):
                runner.validate_annotation({"tags": ["generic_language"], "notes": "Broad praise.", "evidence": evidence}, ["Very good item."], {"generic_language"})

    def fixture(self, root):
        directory = root / "outputs/human_coding_20261130/ai_assisted_v2"
        for folder in [directory, root / "scripts", root / "reports", root / "configs", root / "outputs/analysis"]:
            folder.mkdir(parents=True, exist_ok=True)
        source = root / "outputs/analysis/human_error_coding.csv"
        source.write_text("synthetic private source")
        code = root / "scripts/label_ai_reviews_v2.py"
        code.write_text("synthetic runner")
        config = root / "configs/human_coding.json"
        config.write_text(json.dumps({"source_pack_sha256": sha256_file(source), "tags": {"short_text": "under30", "truncation": "source or input"}}))
        manifest = root / "reports/human_coding_manifest.json"
        manifest.write_text(json.dumps({"primary_case_ids": [f"case-{i}" for i in range(40)]}))
        rows = [dict(case_id=f"case-{i}", reviewed="ai_assisted", annotation_origin="ai", annotation_model_digest="digest",
            notes="Synthetic note.", text="Complete text.", model_id="tfidf_logreg", tags="short_text", minilm_input_tokens="",
            visible_source_cutoff="False", verified_input_truncation="False") for i in range(40)]
        csv_path = directory / "ReviewLens_40_cases_AI_v2.csv"
        def save_rows():
            with csv_path.open("w", newline="", encoding="utf-8") as stream:
                writer = csv.DictWriter(stream, fieldnames=rows[0].keys()); writer.writeheader(); writer.writerows(rows)
        save_rows()
        receipt = dict(cases=40, annotation_origin="ai", human_agreement=None, model_digest="digest",
            runner_sha256=sha256_file(code), csv_sha256=sha256_file(csv_path), manifest_sha256=sha256_file(manifest),
            codebook_sha256=sha256_json_file(config), source_pack_sha256=sha256_file(source),
            tag_counts={"short_text": 40, "truncation": 0}, tokenizer={"limit": 256},
            truncation_subtypes={"visible_source_cutoff": 0, "verified_minilm_input_limit": 0, "both": 0})
        receipt_path = directory / "AI_LABELING_PROVENANCE.json"
        receipt_path.write_text(json.dumps(receipt))
        return rows, save_rows, receipt, receipt_path, csv_path

    def test_frozen_ids_and_mechanical_tags_are_checked(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            rows, save, receipt, target, csv_path = self.fixture(root)
            self.assertEqual(validate_run(root)["cases"], 40)
            rows[0]["case_id"] = rows[1]["case_id"]
            save(); receipt["csv_sha256"] = sha256_file(csv_path); target.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError, "frozen sample"):
                validate_run(root)
            rows[0]["case_id"] = "case-0"; rows[0]["text"] = " ".join(["word"] * 30)
            save(); receipt["csv_sha256"] = sha256_file(csv_path); target.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError, "short-text"):
                validate_run(root)

    def test_changed_inputs_and_human_claims_cannot_publish(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            _, _, receipt, target, csv_path = self.fixture(root)
            csv_path.write_text(csv_path.read_text() + "tampered")
            with self.assertRaisesRegex(ValueError, "changed"):
                validate_run(root)
            receipt["human_agreement"] = 1.0; target.write_text(json.dumps(receipt))
            with self.assertRaisesRegex(ValueError, "no human agreement"):
                validate_run(root)


if __name__ == "__main__":
    unittest.main()
