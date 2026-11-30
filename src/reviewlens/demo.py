"""Local research demonstration: streamlit run src/reviewlens/demo.py."""
import csv
import json
import os
from pathlib import Path
import pandas as pd
import streamlit as st
from reviewlens.io import ROOT,sha256_file
from reviewlens.models import ReviewModel
from reviewlens.demo_logic import parse_csv_bytes,parse_pasted,score_rows,draw_sample,rating_distribution,flagged_label_counts,filter_rows,summarize_rows,group_summaries,export_csv

LABELS={"tfidf_logreg":"Text classifier · TF-IDF","minilm_logreg":"Sentence embeddings · MiniLM",
        "metadata_logreg":"Length and rating baseline","majority":"Majority baseline"}

def discover_artifacts(directory):
    return sorted(Path(directory).glob("*/iid/*.joblib"),key=lambda path:(path.name!="tfidf_logreg.joblib",str(path)))

@st.cache_resource
def load_local_model(path,digest):
    return ReviewModel.load(path)

def main():
    st.set_page_config(page_title="ReviewLens",page_icon="★",layout="wide")
    st.title("ReviewLens")
    st.write("Explore review scores and how filtering changes an average rating.")
    st.caption("Research prototype trained to distinguish original benchmark reviews from generated text. Scores estimate the benchmark source label; they do not verify honesty or product quality.")
    model_dir=Path(os.environ.get("REVIEWLENS_MODEL_DIR",str(ROOT/"models")))
    artifacts=discover_artifacts(model_dir)
    if not artifacts:
        st.info("No trained local model is available yet. Train the IID models using the project README, then reopen this demo.")
        return
    descriptions={str(path):LABELS.get(path.stem,path.stem)+" · "+path.parent.parent.name for path in artifacts}
    selected=st.selectbox("Model",[str(path) for path in artifacts],format_func=lambda value:descriptions[value])
    model=load_local_model(selected,sha256_file(selected))
    default_threshold=float(model.metadata.get("threshold_selected",0.5))
    with st.sidebar:
        st.header("Filter settings")
        retain_all=st.checkbox("Retain every review",value=default_threshold>1)
        threshold=st.slider("Flag scores at or above",0.0,1.0,min(default_threshold,1.0),0.01,disabled=retain_all)
        effective_threshold=1.01 if retain_all else threshold
        st.caption(f"Current threshold: {effective_threshold:.2f} · validation-selected default: {'retain all' if default_threshold>1 else f'{default_threshold:.2f}'}")
        st.caption("Moving the slider explores the retention tradeoff.")
    tab_score,tab_impact,tab_results=st.tabs(["Score reviews","Rating impact","Results"])
    with tab_score:
        st.markdown("**1. Add reviews** — upload a CSV, paste text, or try the built-in sample.")
        col_upload,col_paste=st.columns(2,gap="large")
        with col_upload:
            upload=st.file_uploader("Upload reviews (.csv)",type=["csv"])
            st.caption("Required column: text (or text_/review). Optional: rating, category, group_id.")
        with col_paste:
            pasted=st.text_area("Or paste one review per line",key="pasted_reviews",height=110)
            rating_text=st.text_input("Optional star ratings (comma-separated)",key="pasted_ratings")
        analyze_col,sample_col,_=st.columns([1,2,3])
        analyze=analyze_col.button("Analyze reviews",type="primary",key="analyze")
        sample=sample_col.button("Load sample (200 benchmark reviews)",key="load_sample",help="Seeded draw from the local test split; labels shown are benchmark source labels.")
        if analyze or sample:
            try:
                if sample:
                    rows,errors=load_sample(),[]
                else:
                    rows,errors=parse_csv_bytes(upload.getvalue()) if upload is not None else parse_pasted(pasted,rating_text)
                if len(rows)>5000:raise ValueError("Use at most 5,000 reviews per local demo batch.")
                st.session_state["input_errors"]=errors
                if not rows:raise ValueError("Add at least one valid review.")
                with st.spinner("Scoring reviews locally..."):
                    st.session_state["scored_reviews"]=score_rows(model,rows)
                    st.session_state["scored_model"]=selected
            except (ValueError,KeyError) as exc:
                st.error(str(exc))
                st.session_state.pop("scored_reviews",None)
                if not str(exc).startswith("Add at least"):st.session_state.pop("input_errors",None)
    scored=st.session_state.get("scored_reviews")
    ready=bool(scored) and st.session_state.get("scored_model")==selected
    filtered=filter_rows(scored,effective_threshold) if ready else []
    with tab_score:
        if not ready:
            errors=st.session_state.get("input_errors",[])
            if errors:
                st.warning(f"No valid reviews: {len(errors)} rows were rejected. Fix them and try again.")
                st.dataframe(pd.DataFrame(errors),hide_index=True,width="stretch")
            else:st.info("Nothing scored yet. Add reviews above and press Analyze, or load the sample.")
        else:
            flagged=sum(row["status"]=="Flagged" for row in filtered)
            st.success(f"Scored {len(filtered)} reviews: {flagged} flagged, {len(filtered)-flagged} retained at threshold {effective_threshold:.2f}. See the Rating impact tab for the average.")
            render_scores(model,filtered)
    with tab_impact:
        if not ready:st.info("Score some reviews first. This tab compares the original and estimated filtered average rating.")
        else:render_impact(filtered)
    with tab_results:
        render_results()

def load_sample():
    processed=ROOT/"data/processed"
    try:
        with (processed/"manifests/iid.csv").open(encoding="utf-8",newline="") as stream:
            test_ids={row["row_id"] for row in csv.DictReader(stream) if row["role"]=="test"}
        with (processed/"reviews.csv").open(encoding="utf-8",newline="") as stream:
            records=[row for row in csv.DictReader(stream) if row["row_id"] in test_ids]
    except OSError as exc:
        raise ValueError("Local prepared data not found. Run the data preparation step from the README to enable the sample.") from exc
    return draw_sample(records)

def render_scores(model,filtered):
    errors=st.session_state.get("input_errors",[])
    if errors:
        st.info(f"{len(errors)} invalid rows were excluded. Correct them to include them in the analysis.")
        st.dataframe(pd.DataFrame(errors),hide_index=True,width="stretch")
    if any(row["untested_category"] for row in filtered):
        st.info("Some supplied categories have no validation results for this model. The benchmark covers product-review categories.")
    frame=pd.DataFrame(filtered)
    views=st.tabs(["All reviews","Retained","Flagged","Groups"])
    display=["text","rating","category","score_cg","status","untested_category"]
    if "benchmark_label" in frame:display.append("benchmark_label")
    views[0].dataframe(frame[display],hide_index=True,width="stretch")
    views[1].dataframe(frame.loc[frame.status=="Retained",display],hide_index=True,width="stretch")
    views[2].dataframe(frame.loc[frame.status=="Flagged",display],hide_index=True,width="stretch")
    views[3].dataframe(pd.DataFrame(group_summaries(filtered)),hide_index=True,width="stretch")
    st.download_button("Download scored reviews",export_csv(filtered),file_name="reviewlens_scored_reviews.csv",mime="text/csv")
    if model.model_id=="tfidf_logreg":
        with st.expander("Inspect text-model evidence"):
            index=st.selectbox("Review to inspect",range(len(filtered)),format_func=lambda index:filtered[index]["text"][:90])
            effects=model.feature_contributions(filtered[index])
            st.caption("Weighted terms explain this classifier's logit. They are model evidence, not proof of a deceptive experience.")
            if effects:st.dataframe(pd.DataFrame(effects),hide_index=True,width="stretch")
            else:st.write("No recognized weighted terms for this review.")

def render_impact(filtered):
    summary=summarize_rows(filtered)
    columns=st.columns(4)
    columns[0].metric("Reviews",str(summary["reviews"]))
    columns[1].metric("Retained",str(summary["retained"]))
    columns[2].metric("Original average",f"{summary['original_mean']:.2f} / 5" if summary["original_mean"] is not None else "Unavailable")
    change=None if summary["filtered_mean"] is None or summary["original_mean"] is None else f"{summary['filtered_mean']-summary['original_mean']:+.2f} vs original"
    columns[3].metric("Estimated filtered average",f"{summary['filtered_mean']:.2f} / 5" if summary["filtered_mean"] is not None else "Unavailable",delta=change,delta_color="off")
    st.caption(f"Flagged: {summary['flagged']} · Retained: {summary['coverage']:.1%} · Ratings supplied: {summary['rated_reviews']} · Retained ratings: {summary['retained_rated_reviews']}")
    if summary["retained"]==0:
        st.info("All reviews are flagged at this threshold. No filtered average is defined.")
    elif summary["filtered_mean"] is None:
        st.info("No retained review has a supplied rating. No filtered average is defined.")
    if summary["rated_reviews"]:
        st.subheader("Star distribution before and after filtering")
        dist=pd.DataFrame(rating_distribution(filtered)).set_index("stars")
        dist["Flagged"]=dist["All reviews"]-dist["Retained"]
        st.bar_chart(dist[["Retained","Flagged"]],color=["#28678c","#d98a2b"],x_label="Star rating",y_label="Reviews")
    counts=flagged_label_counts(filtered)
    if counts:
        st.caption(f"Sample only: {counts['flagged_cg']} of {counts['flagged']} flagged reviews carry the benchmark label CG ({counts['total_cg']} CG in the sample). Labels are benchmark source labels, not proof of fraud.")

FIGURES=[("model_comparison.png","TF-IDF has the highest ordinary-test and unseen-category CG F1; MiniLM and the length/rating baseline trail it."),
         ("category_transfer.png","On unseen categories, MiniLM and TF-IDF fall below their source-control F1; the metadata baseline changes little."),
         ("original_review_exclusion.png","Filtering also excludes some original reviews: 1.9-4.0% for TF-IDF, higher at 4-5 stars."),
         ("rating_simulation.png","With a TF-IDF filter, simulated star error is far below keeping every review.")]

def render_results():
    path=ROOT/"reports/results_summary.json"
    try:summary=json.loads(path.read_text(encoding="utf-8"))
    except (OSError,ValueError):
        st.info("reports/results_summary.json was not found; headline numbers are unavailable.")
        return
    st.caption("Measured on the held-out benchmark (run reviewlens_v1_1_cpu). Labels are benchmark source labels, not proof of fraud.")
    table=pd.DataFrame([{"Model":LABELS.get(row["model_id"],row["model_id"]),"Ordinary-test accuracy":f"{row['iid_accuracy']:.3f}",
                         "Ordinary-test CG F1":f"{row['iid_f1_cg']:.3f}","Unseen-category CG F1":f"{row['target_macro_f1_cg']:.3f}"}
                        for row in summary.get("model_comparison",[])])
    st.dataframe(table,hide_index=True,width="stretch")
    st.caption("CG F1 is the F1 score for detecting generated reviews. Unseen-category F1 is the mean over held-out product categories.")
    grid=st.columns(2,gap="large")
    for slot,(name,takeaway) in zip(grid*2,FIGURES):
        figure=ROOT/"reports/figures"/name
        if figure.exists():
            with slot:
                st.image(str(figure),width="stretch")
                st.caption(takeaway)

if __name__=="__main__":main()
