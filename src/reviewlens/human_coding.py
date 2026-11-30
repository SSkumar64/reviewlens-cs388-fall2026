"""Fixed human-coding assignments and descriptive agreement; no automatic labels."""
from collections import Counter,defaultdict
import csv
import hashlib
import json
from pathlib import Path

from .io import sha256_file,sha256_json_file,write_json

FIELDS=["case_id","model_id","category","benchmark_label","predicted_label","rating","score_cg",
        "word_count","text","reviewed","tags","notes"]


def assignments(pack_path,config,config_path):
    if sha256_file(pack_path)!=config["source_pack_sha256"]:
        raise ValueError("Coding pack hash differs from the frozen original; do not substitute a regenerated pack.")
    with Path(pack_path).open(encoding="utf-8-sig",newline="") as stream:cases=list(csv.DictReader(stream))
    if len({item["case_id"] for item in cases})!=len(cases):raise ValueError("Repeated case ID in original pack.")
    strata=defaultdict(list)
    for item in cases:
        if item["correct"].strip().lower()=="false":strata[(item["model_id"],item["category"])].append(item)
    def rank(item,role):
        return hashlib.sha256(f"{config['seed']}\t{role}\t{item['case_id']}".encode()).hexdigest()
    primary=[];overlap=[]
    for key,pool in sorted(strata.items()):
        count=config["errors_per_model_category"]
        if len(pool)<count:raise ValueError(f"Insufficient errors in coding stratum {key}.")
        selected=sorted(pool,key=lambda item:rank(item,"primary"))[:count]
        primary.extend(selected)
        overlap.extend(sorted(selected,key=lambda item:rank(item,"overlap"))[:config["overlap_per_model_category"]])
    primary.sort(key=lambda item:item["case_id"]);overlap.sort(key=lambda item:item["case_id"])
    if len(primary)!=config["expected_primary_cases"] or len(overlap)!=config["expected_overlap_cases"]:
        raise ValueError("Coding assignment counts differ from the agreed plan.")
    manifest={"version":config["version"],"seed":config["seed"],"selection":config["selection"],
              "source_pack_sha256":sha256_file(pack_path),"codebook_sha256":sha256_json_file(config_path),
              "population":"errors in the original 100-case pack; descriptive stratified sample, not population prevalence",
              "primary_case_ids":[item["case_id"] for item in primary],
              "overlap_case_ids":[item["case_id"] for item in overlap],
              "case_provenance":{item["case_id"]:{key:item[key] for key in ["row_id","model_id","category"]} for item in primary}}
    return primary,overlap,manifest


def coding_rows(cases):
    return [{"case_id":item["case_id"],"model_id":item["model_id"],"category":item["category"],
             "benchmark_label":"CG" if int(item["y_true"]) else "OR",
             "predicted_label":"CG" if float(item["score_cg"])>=0.5 else "OR",
             "rating":item["rating"],"score_cg":item["score_cg"],"word_count":len(item["text"].split()),
             "text":item["text"],"reviewed":"","tags":"","notes":""} for item in cases]


def prepare(pack_path,config_path,output_dir,manifest_path):
    config=json.loads(Path(config_path).read_text())
    primary,overlap,manifest=assignments(pack_path,config,config_path)
    output_dir=Path(output_dir);output_dir.mkdir(parents=True,exist_ok=True)
    expected={"shiva":coding_rows(primary),"ashok":coding_rows(overlap)}
    # Validate every existing file before creating anything; never overwrite coding work.
    for role,rows in expected.items():
        path=output_dir/(role+"_coding.csv")
        if path.exists():
            with path.open(encoding="utf-8-sig",newline="") as stream:actual=list(csv.DictReader(stream))
            immutable=[name for name in FIELDS if name not in {"reviewed","tags","notes"}]
            if len(actual)!=len(rows) or any(any(str(first.get(name))!=str(second[name]) for name in immutable)
                                           for first,second in zip(actual,rows)):
                raise FileExistsError("Existing coding sheet differs; choose a new private output directory.")
    manifest_path=Path(manifest_path)
    if manifest_path.exists() and json.loads(manifest_path.read_text())!=manifest:
        raise FileExistsError("Existing assignment manifest differs; preserve it and use a new study version.")
    for role,rows in expected.items():
        path=output_dir/(role+"_coding.csv")
        if not path.exists():
            with path.open("x",encoding="utf-8",newline="") as stream:
                writer=csv.DictWriter(stream,fieldnames=FIELDS,lineterminator="\n")
                writer.writeheader();writer.writerows(rows)
    if not manifest_path.exists():write_json(manifest_path,manifest)
    return {"primary_cases":len(primary),"overlap_cases":len(overlap),
            "source_pack_sha256":manifest["source_pack_sha256"],"annotations":"blank templates; human coding still required"}


def read_annotations(path,expected_ids,allowed_tags):
    with Path(path).open(encoding="utf-8-sig",newline="") as stream:
        reader=csv.DictReader(stream)
        fields=reader.fieldnames or []
        if len(fields)!=len(set(fields)):raise ValueError("Repeated coding CSV columns.")
        if not {"case_id","reviewed","tags","notes"}.issubset(fields):
            raise ValueError("Coding CSV needs case_id, reviewed, tags and notes columns.")
        rows=list(reader)
    if len(rows)!=len(expected_ids) or {item["case_id"] for item in rows}!=set(expected_ids):
        raise ValueError("Missing, repeated or unassigned case IDs in coding CSV.")
    annotations={}
    for item in rows:
        case_id=item["case_id"]
        if (item["reviewed"] or "").strip().lower()!="yes":raise ValueError(f"Incomplete human coding: {case_id} is not reviewed.")
        tags={tag.strip().lower() for tag in (item["tags"] or "").split(";") if tag.strip()}
        if not tags or not tags.issubset(allowed_tags):raise ValueError(f"Missing or unknown tags for {case_id}.")
        if "other_unclear" in tags and not (item["notes"] or "").strip():raise ValueError(f"Explain other_unclear in private notes for {case_id}.")
        annotations[case_id]=sorted(tags)
    return annotations


def analyze(pack_path,config_path,manifest_path,shiva_path,ashok_path):
    config=json.loads(Path(config_path).read_text())
    _,_,expected=assignments(pack_path,config,config_path)
    if json.loads(Path(manifest_path).read_text())!=expected:raise ValueError("Assignment manifest does not match the frozen study.")
    tags=set(config["tags"])
    primary=read_annotations(shiva_path,expected["primary_case_ids"],tags)
    overlap=read_annotations(ashok_path,expected["overlap_case_ids"],tags)
    shared=expected["overlap_case_ids"]
    exact=sum(primary[case_id]==overlap[case_id] for case_id in shared)
    counts=Counter(tag for labels in primary.values() for tag in labels)
    agreements={tag:sum((tag in primary[case_id])==(tag in overlap[case_id]) for case_id in shared)/len(shared)
                for tag in sorted(tags)}
    return {"status":"complete_team_supplied_coding","source_pack_sha256":expected["source_pack_sha256"],
            "codebook_sha256":expected["codebook_sha256"],"manifest_sha256":sha256_file(manifest_path),
            "annotation_sha256":{"shiva":sha256_file(shiva_path),"ashok":sha256_file(ashok_path)},
            "primary_cases":len(primary),"overlap_cases":len(shared),"primary_tag_counts":{tag:counts.get(tag,0) for tag in sorted(tags)},
            "exact_tag_set_agreement":{"agree":exact,"total":len(shared),"fraction":exact/len(shared)},
            "per_tag_binary_agreement":agreements,
            "disagreement_case_ids":[case_id for case_id in shared if primary[case_id]!=overlap[case_id]],
            "case_tags":{"shiva":primary,"ashok":overlap},
            "scope":expected["population"],
            "authorship":"Separate team-supplied coding files; software does not verify who entered labels or their independence.",
            "interpretation":"Multi-label observed patterns, not verified causes of model decisions or proof of review honesty."}


def human_markdown(analysis):
    agreement=analysis["exact_tag_set_agreement"]
    lines=["## Independent human coding","",
           f"The fixed stratified sample has {analysis['primary_cases']} error cases coded by Shiva and {analysis['overlap_cases']} overlapping cases separately coded by Ashok.",
           f"Exact tag-set agreement before reconciliation: {agreement['agree']} / {agreement['total']} ({agreement['fraction']:.1%}).", "",
           "| Tag | Shiva cases | Agreement on overlap |","|---|---:|---:|"]
    for tag,agreement in analysis["per_tag_binary_agreement"].items():
        lines.append(f"| {tag} | {analysis['primary_tag_counts'].get(tag,0)} | {agreement:.1%} |")
    lines += ["","Multiple tags may apply to a case. Counts describe the selected error sample, not all reviews. Agreement compares exact tag sets; the per-tag column compares yes/no membership without chance correction. No automatic reconciliation or causal interpretation is applied.",""]
    return "\n".join(lines)


def human_latex(analysis):
    agreement=analysis["exact_tag_set_agreement"]
    lines=[r"\paragraph{Independent human coding.}",
           f"Shiva coded {analysis['primary_cases']} error cases and Ashok separately coded {analysis['overlap_cases']} overlapping cases. "
           f"Exact tag-set agreement before reconciliation was {agreement['agree']}/{agreement['total']} ({100*agreement['fraction']:.1f}\\%). "
           "The fixed sample selects two errors per model/category stratum from the original coding pack. Tags describe observed patterns, not causes of decisions or population prevalence. Per-tag agreement compares binary tag membership without chance correction.",
           r"\begin{table}[h]",r"\centering",r"\caption{Manual coding of the selected error sample. Multiple tags may apply.}",
           r"\begin{tabular}{lrr}",r"\toprule",r"Tag & Shiva cases & Per-tag agreement\\",r"\midrule"]
    for tag,fraction in analysis["per_tag_binary_agreement"].items():
        label=tag.replace("_",r"\_")
        lines.append(f"{label} & {analysis['primary_tag_counts'][tag]} & {100*fraction:.1f}\\%"+r"\\")
    return "\n".join(lines+[r"\bottomrule",r"\end{tabular}",r"\end{table}",""])


def publish(analysis,report_path,notes_path,latex_path=None):
    report_path=Path(report_path);notes_path=Path(notes_path)
    report=json.loads(report_path.read_text()) if report_path.exists() else {}
    report["human_coding"]=analysis
    report["human_annotation"]="Team-supplied coding; agreement and provenance are in human_coding."
    notes=notes_path.read_text(encoding="utf-8") if notes_path.exists() else "# Error analysis\n"
    start="<!-- HUMAN_CODING_BEGIN -->";end="<!-- HUMAN_CODING_END -->"
    section=start+"\n"+human_markdown(analysis)+end
    if start in notes:
        before,rest=notes.split(start,1)
        _,after=rest.split(end,1)
        notes=before+section+after
    else:notes=notes.rstrip()+"\n\n"+section+"\n"
    write_json(report_path,report)
    notes_path.parent.mkdir(parents=True,exist_ok=True)
    notes_path.write_text(notes,encoding="utf-8")
    if latex_path is not None:Path(latex_path).write_text(human_latex(analysis),encoding="utf-8")
