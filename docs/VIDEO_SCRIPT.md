# ReviewLens recording script

Target: **5 minutes 35 seconds**, including the short application segment. Shiva and Ashok each speak for about half the video. Timings are a rehearsal plan, not a measured recording duration. Aim for 125–140 spoken words per minute and use the actual recording length to check the course's 5–6-minute limit.

| Slide | Speaker | Time | Topic |
|---|---|---|---|
| 1 | Shiva | 0:00–0:25 | ReviewLens |
| 2 | Shiva | 0:25–1:00 | The benchmark measures review source |
| 3 | Shiva | 1:00–1:35 | Category transfer tests a harder question |
| 4 | Ashok | 1:35–2:05 | Four models separate simple signals from text |
| 5 | Ashok | 2:05–2:40 | The lexical model leads on unseen categories |
| 6 | Shiva | 2:40–3:10 | Original criticism survives more often |
| 7 | Ashok | 3:10–3:40 | Short reviews remain the hardest cases |
| 8 | Shiva | 3:40–4:20 | Filtering reduces simulated rating distortion |
| 9 | Ashok | 4:20–5:05 | Local demonstration |
| 10 | Ashok | 5:05–5:35 | A useful benchmark result with clear limits |

## 1. ReviewLens — Shiva, 0:00–0:25

Hi, we are Shiva and Ashok. ReviewLens studies generated product reviews and their effect on ratings. Our project follows the Behavioral Evaluation and Robustness track. We ask whether a detector transfers to unseen product categories, preserves original criticism, and improves rating estimates when generated reviews are added.

## 2. The benchmark measures review source — Shiva, 0:25–1:00

We use the official Salminen and colleagues benchmark. It starts with forty thousand four hundred thirty-two reviews across ten product categories. After removing normalized duplicates, forty thousand four hundred five remain. OR identifies original source text and CG identifies GPT-2-generated text. These labels do not independently verify honesty. The release also lacks product IDs, reviewer IDs, and timestamps. Our rating experiments therefore use simulated category groups, rather than actual product histories.

## 3. Category transfer tests a harder question — Shiva, 1:00–1:35

We protect evaluation boundaries by keeping detected near-duplicate families together. First, an ordinary split gives us training, validation, and test sets. Then ten outer folds each hold out an entire category. The other nine categories supply training, source validation, and source control. Only source validation chooses model regularization and filtering thresholds. Comparing the same fitted model on source control and target reveals a transfer gap. Across four models and eleven manifests, we complete forty-four runs.

## 4. Four models separate simple signals from text — Ashok, 1:35–2:05

Our controls are a majority predictor and a logistic classifier using review length and star rating. The lexical model uses word unigrams and bigrams with TF-IDF. The semantic model freezes a pinned MiniLM sentence encoder and trains a logistic head on its embeddings. Validation chooses C from point one, one, and ten. We do not fine-tune the encoder, so the comparison concerns these specific pipelines rather than every transformer detector.

## 5. The lexical model leads on unseen categories — Ashok, 2:05–2:40

The simple lexical model leads. TF-IDF achieves generated-class F1 of point nine four three on the ordinary split and point nine one zero averaged equally across held-out categories. MiniLM reaches point eight zero seven and point seven six six. The paired target F1 difference favors TF-IDF by about fourteen percentage points, with a family-bootstrap interval that excludes zero. Both text models degrade under category shift. We interpret this as a benchmark-specific result, and do not claim that semantic models always perform worse.

## 6. Original criticism survives more often — Shiva, 2:40–3:10

For filtering, source validation maximizes generated-review removal while excluding at most five percent of original reviews. On targets, low-star originals are removed less often than high-star originals. TF-IDF excludes one point eight six percent of one-to-two-star originals, versus four percent of four-to-five-star originals. That is reassuring for criticism in this dataset. However, five model-category combinations exceed the source five-percent constraint after transfer. We report those violations without retuning on target labels.

## 7. Short reviews remain the hardest cases — Ashok, 3:10–3:40

Our exploratory error analysis uses the full target populations, rather than treating a selected error sample as representative. Reviews shorter than thirty words are hardest for both models. TF-IDF's error rate is about fifteen percent there, compared with under three percent for texts of a hundred words or more. MiniLM shows the same direction. Both models also make highly confident errors. These are descriptive associations, so length and confidence alone cannot tell us whether a reviewer is honest.

## 8. Filtering reduces simulated rating distortion — Shiva, 3:40–4:20

Each simulation samples fifty original reference reviews, then adds generated reviews from the same category. All methods receive identical batches. Here we show fifty added reviews, or fifty percent contamination. TF-IDF lowers positive-injection star error from point two five five to point zero six six. Under negative injection it lowers error from one point three eight five to point three three six. Removing the same number of random reviews does not produce that gain. But without any generated injection, filtering still shifts the original mean slightly. Recovery therefore has a clean-data cost, and the reference remains a sampled OR average.

## 9. Local demonstration — Ashok, 4:20–5:05

The local app makes this tradeoff inspectable. I upload our small synthetic CSV and choose the real TF-IDF artifact. We can see generated-source scores, apply the validation threshold, and compare the original and filtered means alongside retained counts. The app also shows weighted terms and exports scored rows. If we remove every row, the filtered rating becomes undefined. These sample texts are for demonstrating the interface and have no fraud ground truth. A displayed score does not certify honesty.

Screen action: Switch to the running Streamlit app. Upload examples/demo_reviews.csv, choose TF-IDF and score. Point to scores, retained count, means, and one term explanation. Briefly choose retain-all or change threshold, then show export. Pre-open the app and select the file before recording to avoid delays. Return to slide 10.

## 10. A useful benchmark result with clear limits — Ashok, 5:05–5:35

Our main finding is that a lexical baseline performs strongly, but accuracy alone misses transfer failures and rating side effects. Filtering improves simulated recovery while sometimes excluding original feedback. The next validation would use newer generators, independent platforms, and real product histories. We provide reproducible code, aggregate results, and an inspection app. The supported claim is generated-source detection on this benchmark. True ratings and verified review honesty remain beyond what these data establish. Thank you.

## Recording and upload

1. Both review the report and rehearse once with a timer. Record the actual results, including the limitation about original/generated labels.
2. Open the saved deck in this chat. The viewer can export a .pptx for offline recording or sharing with your teammate. The public repository includes this script and slide notes; it does not automatically share your private Spaces deck.
3. Start the local demo before recording: `.venv\\Scripts\\python.exe -m streamlit run src/reviewlens/demo.py`. Use the existing trained workspace or follow ASHOK_HANDOFF.md to recreate artifacts.
4. Record the screen and both speakers using your preferred recorder. Keep the final duration between 5:00 and 6:00. Check audio and the readability of chart labels and the app.
5. Upload to YouTube and choose **Unlisted**. Open the resulting watch link in a signed-out/private window and play it. Do not upload the video file to Canvas.
6. Insert the real link with the final report builder described in SUBMISSION.md. The report's visible draft notice must disappear before submission.

The narration is a draft for the team to review and speak. No recorded video or YouTube upload is claimed.
