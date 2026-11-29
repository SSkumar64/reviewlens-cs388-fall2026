"""Plot verified preparation facts or real supplied evaluation outputs."""
import argparse
import json
import os
from pathlib import Path
from .io import ROOT

os.environ.setdefault("MPLCONFIGDIR",str(ROOT/".cache/matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

def preparation_figure(profile,preparation,output_dir):
    output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    figure,axes=plt.subplots(1,2,figsize=(11,4.4),layout="constrained")
    stars=["1","2","3","4","5"]
    x=np.arange(5)
    for offset,label,color in [(-0.18,"OR","#28678c"),(0.18,"CG","#db8b34")]:
        values=[profile["rating_by_label"][star][label] for star in stars]
        axes[0].bar(x+offset,values,width=0.36,label=label,color=color)
    axes[0].set_xticks(x,stars)
    axes[0].set_xlabel("Star rating")
    axes[0].set_ylabel("Raw review count")
    axes[0].set_title("Source dataset: original (OR) / generated (CG)")
    axes[0].legend(frameon=False)
    iid=next(fold for fold in preparation["folds"] if fold["fold_id"]=="iid")
    roles=["train","validation","test"]
    values=[iid["roles"][role]["n"] for role in roles]
    axes[1].bar(roles,values,color=["#28678c","#76a8b9","#db8b34"])
    for position,value in enumerate(values):
        axes[1].text(position,value+max(values)*0.02,f"{value:,}",ha="center",fontsize=10)
    axes[1].set_ylim(0,max(values)*1.16)
    axes[1].set_ylabel("Clean review count")
    axes[1].set_title("Candidate IID split: near-duplicate families kept together")
    for axis in axes:
        axis.spines[["top","right"]].set_visible(False)
        axis.grid(axis="y",alpha=0.18)
        axis.set_axisbelow(True)
    figure.suptitle("ReviewLens data preparation — no model results",fontsize=13)
    for extension in ["png","svg"]:
        figure.savefig(output_dir/("preparation_overview."+extension),dpi=160)
    plt.close(figure)

def target_figure(report,output_dir):
    groups=[item for item in report["groups"] if item["role"]=="target_test"]
    if not groups:
        raise ValueError("No real target-test prediction results were supplied.")
    models=sorted({item["model_id"] for item in groups})
    figure,axis=plt.subplots(figsize=(11,5),layout="constrained")
    for model in models:
        selected=sorted([item for item in groups if item["model_id"]==model],key=lambda item:item["fold_id"])
        folds=[item["fold_id"] for item in selected]
        if len(folds)!=len(set(folds)):
            raise ValueError("Choose one run per model before plotting.")
        axis.plot([fold.removeprefix("loco__").removesuffix("_5").replace("_"," ") for fold in folds],
                  [item["classification"]["f1_cg"] for item in selected],marker="o",label=model)
    axis.set_ylim(0,1.02)
    axis.set_ylabel("CG-class F1")
    axis.set_xlabel("Held-out category")
    axis.set_title("Supplied held-out predictions: category transfer")
    axis.tick_params(axis="x",rotation=35)
    axis.legend(frameon=False)
    axis.grid(alpha=0.2)
    output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    figure.savefig(output_dir/"target_category_f1.png",dpi=160)
    plt.close(figure)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preparation",action="store_true")
    parser.add_argument("--profile",type=Path,default=ROOT/"reports/data_profile.json")
    parser.add_argument("--preparation-report",type=Path,default=ROOT/"reports/data_preparation.json")
    parser.add_argument("--evaluation",type=Path)
    parser.add_argument("--output-dir",type=Path,default=ROOT/"reports/figures")
    args=parser.parse_args()
    if args.preparation:
        preparation_figure(json.loads(args.profile.read_text()),json.loads(args.preparation_report.read_text()),args.output_dir)
    elif args.evaluation:
        target_figure(json.loads(args.evaluation.read_text()),args.output_dir)
    else:parser.error("Choose --preparation or --evaluation with an actual prediction report.")
    print("Wrote figures to",args.output_dir)

if __name__=="__main__":main()
