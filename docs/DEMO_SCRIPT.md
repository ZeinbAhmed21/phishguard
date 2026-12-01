# Demo Script — PhishGuard Viva Walkthrough

> **Total time: 4 minutes.** Rehearse with a stopwatch at least twice before the viva. Keep `data/samples_emails.txt` and `data/samples_urls.txt` open in a side window so you can paste quickly.

---

## 00:00 – 00:30 | The Opening (30 seconds)

**Open the app** (`streamlit run app.py`). Land on the **Scanner** page.

> *"This is **PhishGuard** — a web application I built that classifies suspicious emails, SMS messages, and URLs as phishing, spam, or safe. It runs a TF-IDF + classical-ML pipeline behind a Streamlit dashboard. I'll walk you through three scans, the dashboard, and the evaluation results."*

Point briefly to the sidebar ("four pages"), and to the "model loaded ✓" indicator with the test F1 number ("the winning classifier was X with a test F1 of Y").

---

## 00:30 – 01:30 | First Scan — A Safe Email (60 seconds)

**Mode:** Email. **Paste** the first SAFE block from `samples_emails.txt` (the project-sync email).

Click **Analyze**.

> *"Routine internal email. The model returns **SAFE**, around 95% confidence. Notice the keywords panel is empty — there's nothing in the body that fires our suspicious-token list."*

Briefly open the probability-distribution expander.

> *"The probability for each class is shown here — this is the raw `predict_proba` output, mapped to the three verdict bands defined in `config.py`. The model is calibrated, not just thresholded."*

---

## 01:30 – 02:30 | Second Scan — A Phishing Email (60 seconds)

**Paste** the first PHISHING block (the PayPal suspension email).

Click **Analyze**.

> *"Classic credential-harvesting phishing. Verdict: **PHISHING**, high confidence. The suspicious tokens are highlighted right in the original text — 'urgent', 'suspended', 'verify', 'click here'. These came from a curated lexicon, intersected with the cleaned tokens. I chose this over raw coefficients because it's easier to defend to a non-ML reader."*

> *"Behind the scenes: the same `clean_text` function ran on this input that ran on every training row — same cleaning, same vectorizer, same model. No training/inference skew."*

---

## 02:30 – 03:15 | Switch to URL Mode + Dashboard (45 seconds)

**Mode:** URL. **Paste** `http://paypa1-secure-login.com/verify`.

Click **Analyze**.

> *"For URLs, I also extract simple lexical signals — the typosquatted brand 'paypa1', the hyphen-heavy hostname. Those are shown alongside the text-model verdict. The model itself stays the final say; the signals are evidence for the analyst."*

Click into the **Dashboard** tab.

> *"Three scans this session. Phishing rate, average confidence, verdicts over time, and the top keywords driving alerts. Everything reads from `data/scan_history.csv` — persistent across app restarts."*

---

## 03:15 – 03:45 | History + Export (30 seconds)

Click into the **History** tab.

> *"Every scan is logged with the timestamp, mode, a 100-character snippet, the verdict, the confidence, and the matched keywords. **I never store the full body** — that's a privacy decision documented in NFR-D1. The analyst can export the table to CSV in one click for ticket attachments."*

Click **Download CSV** to show it works.

---

## 03:45 – 04:00 | Closing — Honesty (15 seconds)

> *"Two honest limitations: the corpus is mostly English, so non-English phishing is out of scope; and the lexical URL signals are heuristics, not a trained URL model. If I had another sprint, the next step would be a dedicated URL feature extractor and a multilingual embedding for the email side. Thank you — happy to take questions."*

---

## Backup Pocket Answers (Common Viva Questions)

**Q: Why classical ML and not a transformer?**
> *"Three reasons: it trains in ten minutes on CPU, it's defensible end-to-end in a viva, and the lift from BERT on this dataset is real but small — maybe 2 to 4 F1 points — at a 50× cost in compute. The brief asked for a focused, shippable system."*

**Q: Why these three classifiers?**
> *"Logistic Regression is the linear baseline and the easiest to interpret. Multinomial NB is the historical workhorse for text and the fastest to train. Random Forest is the strong non-linear baseline. Comparing across these three covers the design space without overlap."*

**Q: How do you know your evaluation is honest?**
> *"The test set is held out from the start and only touched once, after CV picked the winner. The gold case file `eval_cases.jsonl` is also separate from training data. Both are documented in `DATA_CARD.md`."*

**Q: What's the biggest weakness?**
> *"Recall on the minority class — if our spam class is small, we can show a great accuracy and still miss a fifth of the spam. That's why the metrics JSON reports per-class precision, recall, and F1, not just overall accuracy. And it's why the demo uses confidence bands, not a hard 50% threshold."*
