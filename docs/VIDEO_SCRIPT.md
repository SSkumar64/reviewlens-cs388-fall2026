# ReviewLens recording script

Target: **5 minutes 35 seconds**. The first three slides introduce the problem, the ReviewLens solution, and the key findings. Shiva and Ashok share the narration. Timings are a rehearsal plan, not a recorded duration; measure the actual video to check the required 5–6-minute limit.

| Slide | Speaker | Time | Topic |
|---|---|---|---|
| 1 | Shiva | 0:00–0:30 | ReviewLens: The problem |
| 2 | Shiva | 0:30–1:00 | Our solution: ReviewLens |
| 3 | Shiva | 1:00–1:35 | Key findings |
| 4 | Ashok | 1:35–2:10 | Benchmark and evaluation |
| 5 | Ashok | 2:10–2:40 | Models and controls |
| 6 | Shiva | 2:40–3:10 | Preserving original reviews |
| 7 | Shiva | 3:10–3:50 | Simulated rating recovery |
| 8 | Ashok | 3:50–4:20 | Exploratory error analysis |
| 9 | Ashok | 4:20–5:05 | Local demonstration |
| 10 | Ashok | 5:05–5:35 | Conclusions and next steps |

## 1. ReviewLens: The problem — Shiva, 0:00–0:30

Hi, we are Shiva and Ashok. Generated product reviews can shift an average star rating. A detector can help, but it can also discard original customer feedback, especially when the product category changes. High accuracy alone misses that tradeoff. Our Behavioral Evaluation and Robustness project asks how well review filtering transfers, what it removes, and whether the remaining ratings better recover an original reference.

## 2. Our solution: ReviewLens — Shiva, 0:30–1:00

ReviewLens combines trained review classifiers with an inspection app. It assigns each review a generated-source score, applies a threshold chosen using source validation, and compares the original and estimated filtered averages with retained counts. We evaluate lexical and frozen semantic models against simple controls. The app exposes scoring, rating impact, and saved results. Scores describe the benchmark source label and do not certify honesty.

## 3. Key findings — Shiva, 1:00–1:35

Our strongest model is the lexical TF-IDF classifier. It reaches generated-class F1 of point nine four three on the ordinary split and point nine one zero across held-out categories. Frozen MiniLM reaches point eight zero seven and point seven six six. The paired difference favors TF-IDF by about fourteen F1 points. Filtering also improves simulated rating recovery, although it can exclude original feedback. I will show the evaluation behind these findings next.

## 4. Benchmark and evaluation — Ashok, 1:35–2:10

We use the official Salminen benchmark: forty thousand four hundred five deduplicated reviews across ten product categories. OR means original source text and CG means GPT-2-generated text. Neither label independently verifies honesty. We keep detected near-duplicate families together. Alongside an ordinary split, ten folds each hold out one category. Only the other nine categories supply training and validation. Across four models and eleven manifests, we complete forty-four runs.

## 5. Models and controls — Ashok, 2:10–2:40

The majority predictor gives a minimal control. A metadata classifier uses review length and star rating. TF-IDF uses word unigrams and bigrams with a logistic head. The semantic classifier freezes a pinned MiniLM encoder and fits a logistic head to its sentence embeddings. Source validation chooses regularization from point one, one, and ten. The comparison concerns these specific pipelines, rather than every transformer detector.

## 6. Preserving original reviews — Shiva, 2:40–3:10

Our source-validation threshold maximizes generated-review removal while excluding at most five percent of original reviews. On targets, TF-IDF excludes one point eight six percent of low-star originals and four percent of high-star originals. Original criticism is therefore preserved more often in this corpus. However, five model-category combinations exceed the source constraint after transfer. We report those violations without retuning on target labels.

## 7. Simulated rating recovery — Shiva, 3:10–3:50

Because product IDs are absent, we simulate category groups. Each batch samples fifty original reference reviews, then adds generated reviews from the same category. All methods receive identical batches. With fifty added reviews, TF-IDF lowers positive-injection star error from point two five five to point zero six six. Under negative injection it lowers error from one point three eight five to point three three six. Matched random removal does not produce that gain. Filtering also shifts clean original averages slightly, so recovery has a cost.

## 8. Exploratory error analysis — Ashok, 3:50–4:20

Across all held-category predictions, reviews below thirty word tokens have the highest error rates. TF-IDF makes about fifteen percent errors there, compared with under three percent on texts of a hundred words or more. Separately, local AI coded forty fixed errors, tagging twenty short texts and four source or input truncations. These tags are exploratory and AI-assisted. We report no independent human agreement or causal explanation.

## 9. Local demonstration — Ashok, 4:20–5:05

The app has three tabs. In Score reviews, I upload our synthetic CSV and use the trained TF-IDF model. Rating impact shows the original and estimated filtered averages, with retained and flagged counts. Results displays the saved benchmark metrics. The sample button can load two hundred local benchmark reviews. We can inspect term evidence, adjust the threshold, and export scored rows. An empty retained set has no filtered average. These synthetic examples demonstrate the interface and have no fraud ground truth.

Screen action: Pre-open the app and examples/demo_reviews.csv. Analyze in Score reviews, show averages/counts in Rating impact, then show Results. Briefly show retain-all or export if time permits. Return to slide 10.

## 10. Conclusions and next steps — Ashok, 5:05–5:35

ReviewLens makes the benefits and costs of filtering inspectable. A lexical baseline performs strongly, but category transfer can break a source exclusion constraint. Filtering improves simulated recovery while sometimes removing original feedback. The next tests need newer generators, independent platforms, and real product histories. Our supported claim is generated-source detection on this benchmark. Review honesty and true product quality remain beyond these data. Thank you.

## Recording and upload

1. Both review the report and rehearse once with a timer. Record the actual results, including the limitation about original/generated labels.
2. Open `docs/presentation/ReviewLens_Recording_Deck.pptx` in PowerPoint. It contains ten slides and the timed speaker notes. The earlier saved Spaces deck is read-only through the current connection; this updated file is the recording copy. Keep the rehearsal near 5:35 and measure the actual recording.
3. Start the local demo before recording: `.venv\\Scripts\\python.exe -m streamlit run src/reviewlens/demo.py`. Use the existing trained workspace or follow ASHOK_HANDOFF.md to recreate artifacts.
4. Record the screen and both speakers using your preferred recorder. Keep the final duration between 5:00 and 6:00. Check audio and the readability of chart labels and the app.
5. Upload to YouTube and choose **Unlisted**. Open the resulting watch link in a signed-out/private window and play it. Do not upload the video file to Canvas.
6. Insert the real link with the final report builder described in SUBMISSION.md. The report's visible draft notice must disappear before submission.

The narration is a draft for the team to review and speak. No recorded video or YouTube upload is claimed.
