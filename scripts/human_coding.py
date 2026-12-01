"""Prepare private blank assignments, or analyze completed human coding CSVs."""
import argparse
import json
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from reviewlens.human_coding import prepare,analyze,publish


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=["prepare","analyze"])
    parser.add_argument("--pack",type=Path,default=ROOT/"outputs/analysis/human_error_coding.csv")
    parser.add_argument("--config",type=Path,default=ROOT/"configs/human_coding.json")
    parser.add_argument("--manifest",type=Path,default=ROOT/"reports/human_coding_manifest.json")
    parser.add_argument("--private-dir",type=Path,default=ROOT/"outputs/human_coding_20261130")
    parser.add_argument("--shiva",type=Path)
    parser.add_argument("--ashok",type=Path)
    parser.add_argument("--report",type=Path,default=ROOT/"reports/error_analysis.json")
    parser.add_argument("--notes",type=Path,default=ROOT/"docs/ERROR_ANALYSIS.md")
    parser.add_argument("--latex",type=Path,default=ROOT/"report/human_analysis.tex")
    args=parser.parse_args()
    try:
        if args.action=="prepare":
            summary=prepare(args.pack,args.config,args.private_dir,args.manifest)
        else:
            if args.shiva is None or args.ashok is None:parser.error("analyze requires --shiva and --ashok completed CSVs")
            result=analyze(args.pack,args.config,args.manifest,args.shiva,args.ashok)
            publish(result,args.report,args.notes,args.latex)
            summary={"primary_cases":result["primary_cases"],"overlap_cases":result["overlap_cases"],
                     "exact_tag_set_agreement":result["exact_tag_set_agreement"]}
    except (ValueError,FileExistsError) as error:parser.error(str(error))
    print(json.dumps(summary,indent=2))


if __name__=="__main__":main()
