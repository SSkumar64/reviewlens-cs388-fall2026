# ReviewLens recording script

Target: about **5:40**, one presenter. The times are a rehearsal plan, so measure the real recording and keep it between 5:00 and 6:00. The same text is in the speaker notes of `docs/presentation/ReviewLens_Recording_Deck.pptx`.

| Slide | Time | Topic |
|---|---|---|
| 1 | 0:00-0:30 | ReviewLens |
| 2 | 0:30-1:05 | Why review filtering is tricky |
| 3 | 1:05-1:40 | What ReviewLens does |
| 4 | 1:40-2:15 | How we tested it |
| 5 | 2:15-2:55 | A simple text model works best |
| 6 | 2:55-3:40 | Filtering pulls the rating back |
| 7 | 3:40-4:15 | Where it goes wrong |
| 8 | 4:15-5:05 | The ReviewLens demo |
| 9 | 5:05-5:40 | What to take away |

## 1. ReviewLens (0:00-0:30)

Hi, this is ReviewLens, our CS 388 final project. It fits the Behavioral Evaluation and Robustness track: we test how a review filter behaves when the conditions change, and in particular what happens when it meets a product category it has never seen. The question we care about is simple. Can we filter out machine-written reviews without throwing away the real ones?

## 2. Why review filtering is tricky (0:30-1:05)

Here is the problem. Machine-written reviews can push an average rating up or down. Add a batch of fake five-star reviews and a product looks better than it is. Add a batch of one-star reviews and it looks worse. A detector can remove them, but a detector also makes mistakes, and those mistakes land on real customers. Accuracy alone hides that. So we ask two things: how much does filtering help the rating, and what does it cost?

## 3. What ReviewLens does (1:05-1:40)

ReviewLens does three things. It scores every review for how much it looks like machine-written text. It flags the reviews above a cutoff, and we choose that cutoff on validation data so the test reviews stay untouched. Then it shows the average rating before and after filtering, along with how many reviews were kept. One caution: a high score only says a review resembles the generated text in our benchmark. It does not prove anyone cheated.

## 4. How we tested it (1:40-2:15)

We used a public benchmark of forty thousand four hundred and five reviews across ten product categories. About half are original Amazon reviews and half were written by GPT-2. We compared four models, from a simple length-and-rating baseline up to sentence embeddings. The hard test is to train on nine categories and test on the tenth, one the model has never seen, and then repeat that for all ten. That tells us whether a filter still works in a new setting.

## 5. A simple text model works best (2:15-2:55)

Here are the results. The scores on the chart measure how well each model finds generated reviews, where one would be perfect. The word-pattern model, TF-IDF, does best. It scores about point nine four on the regular test and point nine one on categories it never saw. The sentence-embedding model is clearly behind, by roughly fourteen points on unseen categories, and the length-and-rating baseline trails further. So a simple model wins here, and it holds up in new categories.

## 6. Filtering pulls the rating back (2:55-3:40)

Now the rating. We simulated product pages by mixing fifty original reviews with fifty generated ones, then compared the average rating with and without the filter. With fake five-star reviews added, the error in the average drops from about point two five stars to about point zero seven. With fake one-star reviews, it drops from about one point four to about point three. But it has a cost. Roughly two to four percent of original reviews get flagged as well, and in five held-out cases that went past the five percent limit we aimed for.

## 7. Where it goes wrong (3:40-4:15)

When does the best model get it wrong? Mostly on short reviews. Under thirty words, it is wrong about fifteen percent of the time. At a hundred words or more, that falls below three percent. This is a pattern we observed across all the held-out predictions, so we describe it but don't claim to know why. A short review simply gives the model less to go on, and that matters for anyone using a filter like this.

## 8. The ReviewLens demo (4:15-5:05)

Now a quick look at the app. I'll switch to it and run the example reviews. On the first tab you paste or upload reviews and get a score for each one, flagged or kept. The second tab shows the average rating before and after filtering, with the counts. The third tab holds the saved results. The example reviews in this demo are made up, so this just shows how the tool works. [Switch to the live app, then come back to this deck.]

## 9. What to take away (5:05-5:40)

To wrap up. A simple text model finds generated reviews well, even in categories it never saw. Filtering cut the simulated rating error by about three quarters, but it also removes some real reviews, so the cost is real. And our labels mark original versus GPT-2 text, not fraud. The next tests are newer generators, other platforms, and real product histories. Thanks for watching.

## Recording and upload

1. Read the report once and rehearse with a timer.
2. Open `docs/presentation/ReviewLens_Recording_Deck.pptx` in PowerPoint. It has nine slides with the narration in the notes.
3. Start the local demo before recording: `.venv\Scripts\python.exe -m streamlit run src/reviewlens/demo.py`. On slide 8, switch to the app, upload `examples/demo_reviews.csv`, press Analyze reviews, then show Rating impact and Results. Come back to slide 9.
4. Record the screen and your voice with any recorder. Check the audio and that the chart labels and the app are readable.
5. Upload to YouTube as **Unlisted**, open the link in a signed-out window and play it. Do not upload the video file to Canvas.
6. Give Shiva the link and the exact duration for the final report build described in SUBMISSION.md.
