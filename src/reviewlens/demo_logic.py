"""Structured input validation and transparent local review summaries."""
import csv
import io
import math
import numpy as np
from .data import tokens
from .metrics import check_threshold

def _rating(value):
    if value is None or str(value).strip()=="":
        return None
    numeric=float(value)
    if not math.isfinite(numeric) or numeric not in {1,2,3,4,5}:
        raise ValueError("Rating must be a whole number from 1 to 5.")
    return int(numeric)

def _parse_csv_bytes(content):
    try:text=content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:raise ValueError("Use a UTF-8 CSV file.") from exc
    reader=csv.DictReader(io.StringIO(text),strict=True)
    fields=reader.fieldnames or []
    if len(fields)!=len(set(fields)):
        raise ValueError("CSV has duplicate column names.")
    candidates=[name for name in ["text","text_","review"] if name in fields]
    if not candidates:
        raise ValueError("CSV needs a text, text_, or review column.")
    text_column=candidates[0]
    rows,errors=[],[]
    for number,raw in enumerate(reader,2):
        try:
            if None in raw or raw.get(text_column) is None:
                raise ValueError("Row has a different number of columns.")
            review=raw[text_column]
            if not review.strip():raise ValueError("Review text is empty.")
            rating=_rating(raw.get("rating"))
            rows.append({"row_id":f"upload-{number}","text":review,"rating":rating,
                         "category":(raw.get("category") or "").strip(),
                         "group_id":(raw.get("group_id") or "").strip() or "All uploaded reviews",
                         "n_words":len(tokens(review))})
        except (ValueError,TypeError) as exc:
            errors.append({"csv_row":number,"reason":str(exc)})
    return rows,errors

def parse_csv_bytes(content):
    try:
        return _parse_csv_bytes(content)
    except csv.Error as exc:
        raise ValueError("Malformed CSV: "+str(exc)) from exc

def parse_pasted(text,ratings=""):
    reviews=[line for line in text.splitlines() if line.strip()]
    if not reviews:return [],[]
    values=[value.strip() for value in ratings.split(",")] if ratings.strip() else [""]*len(reviews)
    if len(values)!=len(reviews):raise ValueError("Provide one comma-separated rating per review, or leave ratings blank.")
    buffer=io.StringIO()
    writer=csv.writer(buffer);writer.writerow(["text","rating"])
    writer.writerows(zip(reviews,values))
    return parse_csv_bytes(buffer.getvalue().encode())

def _canonical_category(category):
    return category.casefold().removesuffix("_5").replace("_"," ").strip()

def score_rows(model,rows):
    if not rows:raise ValueError("No valid reviews to analyze.")
    if model.model_id=="metadata_logreg" and any(row["rating"] is None for row in rows):
        raise ValueError("The metadata baseline requires ratings on every row. Choose a text model for text-only reviews.")
    scores=np.asarray(model.predict_score(rows),dtype=float)
    if scores.shape!=(len(rows),) or not np.all(np.isfinite(scores)) or np.any((scores<0)|(scores>1)):
        raise ValueError("Model returned invalid generated-review scores.")
    known={_canonical_category(value) for value in model.metadata.get("training_categories",[])}
    return [{**row,"score_cg":float(score),
             "untested_category":bool(row["category"]) and _canonical_category(row["category"]) not in known}
            for row,score in zip(rows,scores)]

def filter_rows(scored,threshold):
    threshold=check_threshold(threshold)
    return [{**row,"status":"Flagged" if row["score_cg"]>=threshold else "Retained"} for row in scored]

def summarize_rows(filtered):
    retained=[row for row in filtered if row["status"]=="Retained"]
    rated=[row["rating"] for row in filtered if row["rating"] is not None]
    retained_rated=[row["rating"] for row in retained if row["rating"] is not None]
    return {"reviews":len(filtered),"retained":len(retained),"flagged":len(filtered)-len(retained),
            "coverage":len(retained)/len(filtered) if filtered else None,
            "rated_reviews":len(rated),"retained_rated_reviews":len(retained_rated),
            "original_mean":float(np.mean(rated)) if rated else None,
            "filtered_mean":float(np.mean(retained_rated)) if retained_rated else None}

def group_summaries(filtered):
    groups=sorted({row["group_id"] for row in filtered})
    return [{"group_id":group,**summarize_rows([row for row in filtered if row["group_id"]==group])} for group in groups]

def export_csv(filtered):
    output=io.StringIO()
    fields=["text","rating","category","group_id","score_cg","status","untested_category"]
    writer=csv.DictWriter(output,fieldnames=fields,extrasaction="ignore",lineterminator="\n")
    writer.writeheader();writer.writerows(filtered)
    return output.getvalue().encode("utf-8")

def draw_sample(records,size=200,seed=388):
    """Seeded, label-balanced draw of benchmark rows (dicts with text, rating, category, label)."""
    rng=np.random.default_rng(seed)
    chosen=[]
    for label in ("OR","CG"):
        pool=[row for row in records if row.get("label")==label]
        take=min(size//2,len(pool))
        chosen+=[pool[i] for i in rng.choice(len(pool),take,replace=False)]
    rows=[]
    for number,i in enumerate(rng.permutation(len(chosen)),1):
        row=chosen[i]
        rows.append({"row_id":f"sample-{number}","text":row["text"],"rating":_rating(row.get("rating")),
                     "category":str(row.get("category","")).strip(),"group_id":"Sample reviews",
                     "n_words":len(tokens(row["text"])),"benchmark_label":row["label"]})
    return rows

def rating_distribution(filtered):
    """Star counts (1-5) for all reviews and for retained reviews."""
    rated=[row for row in filtered if row["rating"] is not None]
    return [{"stars":star,"All reviews":sum(r["rating"]==star for r in rated),
             "Retained":sum(r["rating"]==star and r["status"]=="Retained" for r in rated)} for star in range(1,6)]

def flagged_label_counts(filtered):
    """Benchmark-label breakdown of flagged rows; None when rows carry no benchmark label."""
    if not any("benchmark_label" in row for row in filtered):return None
    flagged=[row for row in filtered if row["status"]=="Flagged"]
    return {"flagged":len(flagged),"flagged_cg":sum(row.get("benchmark_label")=="CG" for row in flagged),
            "total_cg":sum(row.get("benchmark_label")=="CG" for row in filtered)}
