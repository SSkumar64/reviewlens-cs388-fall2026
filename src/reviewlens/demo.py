"""Local research demonstration: streamlit run src/reviewlens/demo.py."""
import os
from pathlib import Path
import pandas as pd
import streamlit as st
from reviewlens.io import ROOT,sha256_file
from reviewlens.models import ReviewModel
from reviewlens.demo_logic import parse_csv_bytes,parse_pasted,score_rows,filter_rows,summarize_rows,group_summaries,export_csv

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
        st.caption(f"Current threshold: {effective_threshold:.2f}")
        st.caption("The default was selected on validation data. Moving the slider explores the retention tradeoff.")
    upload=st.file_uploader("Upload reviews (.csv)",type=["csv"])
    st.caption("Required: text (or text_/review). Optional: rating, category, group_id. A group ID is used only when you supply one.")
    pasted=st.text_area("Or paste one review per line",key="pasted_reviews",height=130)
    rating_text=st.text_input("Optional star ratings (comma-separated)",key="pasted_ratings")
    if st.button("Analyze reviews",type="primary",key="analyze"):
        try:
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
    scored=st.session_state.get("scored_reviews")
    if not scored or st.session_state.get("scored_model")!=selected:return
    errors=st.session_state.get("input_errors",[])
    if errors:
        st.info(f"{len(errors)} invalid rows were excluded. Correct them to include them in the analysis.")
        st.dataframe(pd.DataFrame(errors),hide_index=True,width="stretch")
    filtered=filter_rows(scored,effective_threshold)
    summary=summarize_rows(filtered)
    columns=st.columns(4)
    columns[0].metric("Reviews",str(summary["reviews"]))
    columns[1].metric("Retained",str(summary["retained"]))
    columns[2].metric("Original average",f"{summary['original_mean']:.2f} / 5" if summary["original_mean"] is not None else "Unavailable")
    columns[3].metric("Estimated filtered average",f"{summary['filtered_mean']:.2f} / 5" if summary["filtered_mean"] is not None else "Unavailable")
    st.caption(f"Flagged: {summary['flagged']} · Retained: {summary['coverage']:.1%} · Ratings supplied: {summary['rated_reviews']} · Retained ratings: {summary['retained_rated_reviews']}")
    if summary["retained"]==0:
        st.info("All reviews are flagged at this threshold. No filtered rating is defined.")
    elif summary["filtered_mean"] is None:
        st.info("No retained review has a supplied rating. Review scores are available below.")
    if any(row["untested_category"] for row in filtered):
        st.info("Some supplied categories have no validation results for this model. The benchmark covers product-review categories.")
    frame=pd.DataFrame(filtered)
    tabs=st.tabs(["All reviews","Retained","Flagged","Groups"])
    display=["text","rating","category","score_cg","status","untested_category"]
    tabs[0].dataframe(frame[display],hide_index=True,width="stretch")
    tabs[1].dataframe(frame.loc[frame.status=="Retained",display],hide_index=True,width="stretch")
    tabs[2].dataframe(frame.loc[frame.status=="Flagged",display],hide_index=True,width="stretch")
    tabs[3].dataframe(pd.DataFrame(group_summaries(filtered)),hide_index=True,width="stretch")
    if summary["rated_reviews"]:
        counts=frame.dropna(subset=["rating"]).groupby(["rating","status"]).size().unstack(fill_value=0)
        st.subheader("Rating distribution")
        st.bar_chart(counts)
    st.download_button("Download scored reviews",export_csv(filtered),file_name="reviewlens_scored_reviews.csv",mime="text/csv")
    if model.model_id=="tfidf_logreg":
        with st.expander("Inspect text-model evidence"):
            index=st.selectbox("Review to inspect",range(len(filtered)),format_func=lambda index:filtered[index]["text"][:90])
            effects=model.feature_contributions(filtered[index])
            st.caption("Weighted terms explain this classifier's logit. They are model evidence, not proof of a deceptive experience.")
            if effects:st.dataframe(pd.DataFrame(effects),hide_index=True,width="stretch")
            else:st.write("No recognized weighted terms for this review.")

if __name__=="__main__":main()
