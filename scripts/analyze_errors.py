"""Exploratory diagnostics from fixed held-category predictions; no refitting."""
import csv,json,re,sys,hashlib
from pathlib import Path
from collections import defaultdict
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"src"))
from reviewlens.io import read_processed,write_json,sha256_file
from reviewlens.results import target_scores
def main():
    rows=read_processed(ROOT/"data/processed/reviews.csv")
    scores,hashes=target_scores(ROOT/"outputs/experiments/reviewlens_v1_1_cpu/predictions",rows,"reviewlens_v1_1_cpu")
    buckets=defaultdict(lambda:{"n":0,"errors":0,"n_or":0,"false_positive":0,"n_cg":0,"false_negative":0})
    confidence={}; disagreement={"n":len(rows),"disagree":0,"tfidf_only_correct":0,"minilm_only_correct":0,"both_wrong":0}
    for row in rows:
        text=row["text"]; words=re.findall(r"\b\w+\b",text.lower())
        grams=[tuple(words[i:i+4]) for i in range(max(0,len(words)-3))]
        flags={"word_count":"1-29" if len(words)<30 else "30-99" if len(words)<100 else "100+",
            "repeated_4gram":"yes" if len(grams)!=len(set(grams)) else "no",
            "rating":"1-2" if row["rating"]<=2 else "3" if row["rating"]==3 else "4-5"}
        good={}
        for model,model_scores in scores.items():
            score=model_scores[row["row_id"]]; y=row["y"]; pred=int(score>=.5); good[model]=pred==y
            for kind,group in list(flags.items())+[("label",row["label"]),("category",row["category"])]:
                b=buckets[(model,kind,group)];b["n"]+=1;b["errors"]+=pred!=y
                b["n_or"]+=y==0;b["false_positive"]+=y==0 and pred==1
                b["n_cg"]+=y==1;b["false_negative"]+=y==1 and pred==0
        a,b=good["tfidf_logreg"],good["minilm_logreg"]
        disagreement["disagree"]+=a!=b;disagreement["tfidf_only_correct"]+=a and not b
        disagreement["minilm_only_correct"]+=b and not a;disagreement["both_wrong"]+=not a and not b
    for model,ms in scores.items():
        errors=[r for r in rows if (ms[r["row_id"]]>=.5)!=bool(r["y"])]
        confidence[model]={"errors":len(errors),"high_confidence_errors":sum(ms[r["row_id"]]>=.9 or ms[r["row_id"]]<=.1 for r in errors),
            "false_positive":sum(r["y"]==0 for r in errors),"false_negative":sum(r["y"]==1 for r in errors)}
    groups=[dict(model_id=k[0],kind=k[1],group=k[2],**v,error_rate=v["errors"]/v["n"]) for k,v in sorted(buckets.items())]
    out={"stage":"Exploratory after final tests; no settings/model changes",
        "scope":"All 40405 reviews, one held-category prediction per model and review; descriptive associations, not causes.",
        "rules":{"words":"Unicode word tokens, lowercase; bands <30, 30-99, >=100","repeated_4gram":"At least one repeated contiguous lowercase four-word sequence"},
        "prediction_sha256":hashes,"groups":groups,"confidence":confidence,"disagreement":disagreement,
        "human_annotation":"No independent human annotations or agreement statistics were produced."}
    destination=ROOT/"reports/error_analysis.json"
    if destination.exists():
        previous=json.loads(destination.read_text())
        if "human_coding" in previous:
            human=previous["human_coding"]
            if previous.get("prediction_sha256")!=hashes or human["source_pack_sha256"]!=sha256_file(ROOT/"outputs/analysis/human_error_coding.csv"):
                raise ValueError("Existing human study has different provenance; preserve it and revalidate before replacing diagnostics.")
            out["human_coding"]=human
            out["human_annotation"]=previous["human_annotation"]
    write_json(destination,out)
    print(json.dumps({"confidence":confidence,"disagreement":disagreement,"length":[g for g in groups if g["kind"]=="word_count"]},indent=2))
if __name__=="__main__":main()
