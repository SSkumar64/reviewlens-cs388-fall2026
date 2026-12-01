"""Export verified aggregate AI results; private text and labels stay local."""
import argparse
from reviewlens.ai_coding import validate_run, latex_fragment
from reviewlens.io import ROOT, write_json


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", type=int, choices=[1, 2], default=2)
    parser.add_argument("--latex", action="store_true")
    args = parser.parse_args()
    if args.latex and args.version != 2:
        raise ValueError("Only the full-codebook v2 run belongs in the current report.")
    receipt = validate_run(ROOT, args.version)
    result = {**receipt,
        "method": "Local structured AI annotation with validated source segments and mechanical word/token checks.",
        "sample": "40 fixed errors, two per model/category stratum; descriptive multi-label counts.",
        "independent_human_labels_used_in_this_run": 0,
        "case_level_labels": "Private; review text, per-case labels, notes and responses are excluded from Git.",
        "reproduction_script": "scripts/label_ai_reviews.py" if args.version == 1 else "scripts/label_ai_reviews_v2.py",
        "aggregate_export_script": "scripts/export_ai_coding_summary.py",
        "human_ai_agreement_status": "Not reported: supplied 20-case sheet has unconfirmed authorship/independence."}
    write_json(ROOT / "reports" / ("ai_assisted_coding_v1.json" if args.version == 1 else "ai_assisted_coding.json"), result)
    if args.latex:
        (ROOT / "report/human_analysis.tex").write_text(latex_fragment(receipt), encoding="utf-8", newline="\n")
    print(f"Validated AI v{args.version}: 40 cases, aggregate-only export, no human agreement claim.")


if __name__ == "__main__":
    main()
