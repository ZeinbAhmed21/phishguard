# PhishGuard - Final Report

**Zeinab Ahmed** - Faculty of Computers & Information, Helwan National University
Sprints AI & Machine Learning Boot Camp - Graduation Project, Sprint 3 (Agentic AI)
December 2026

## 1. Problem

Phishing remains the most reported initial attack vector: a convincing message plus a
link is enough to harvest credentials. A junior SOC analyst receiving a forwarded
suspicious message needs three things fast - a verdict, how confident the system is,
and the evidence behind it. PhishGuard is a Streamlit app that takes an email, an SMS
or a URL and returns exactly that, with three verdict bands (PHISHING >= 0.70,
SUSPICIOUS 0.50-0.70, SAFE < 0.50) and a scan history the analyst can export.

## 2. Dataset and ethics

Two public corpora are combined into a three-class scheme:

| Source | Rows used | Classes contributed |
|---|---|---|
| Kaggle phishing email dataset (Naser Abdullah Alam) | 18,634 raw -> after cleaning part of 22,191 | phishing, safe |
| UCI SMS Spam Collection | 5,574 | spam, safe |

After cleaning, exact-duplicate removal (2,003 rows) and de-duplication against the
20 gold cases and 20 demo samples, 22,191 rows remain: 15,160 safe (68.3%), 6,435
phishing (29.0%) and 596 spam (2.7%). The imbalance is the central difficulty of this
project: accuracy is a misleading headline metric here, so every result below is
reported per class. `class_weight="balanced"`, stratified splits and per-class
metrics are the mitigations. No real person's live mail was added, and the app stores
only a 100-character snippet of each scan.

## 3. Preprocessing

`utils/preprocess.py::clean_text` is the single entry point shared by training and
inference: NFKC normalisation, HTML stripping, lowercasing, masking of URLs, email
addresses and numbers with `<url>` / `<email>` / `<num>` (replaced, never deleted -
a link is a signal), whitespace collapse, then regex tokenisation with a stopword
list. A tiny suffix stripper makes `clicking`, `clicked` and `click` the same token.
An A/B test in `notebooks/02_preprocessing.ipynb` compares this with no
normalisation on a 6,000-row slice. The deliberate trade-off is dropping NLTK/spaCy:
a fresh clone trains and predicts with zero downloaded model assets.

## 4. Modelling

One `Pipeline` per candidate: `TfidfVectorizer(ngram_range=(1,2), min_df=2,
max_df=0.95, max_features=20_000, sublinear_tf=True)` plus the classifier. The
vectoriser is fitted inside the pipeline on the training split only, so there is no
leakage. Three classifiers were compared with 5-fold stratified CV scored on weighted
F1:

| Model | CV weighted F1 (mean +/- std) |
|---|---|
| Logistic Regression (balanced, liblinear) | **0.9605 +/- 0.0013** |
| Multinomial Naive Bayes (calibrated, sigmoid) | 0.9507 +/- 0.0028 |
| Random Forest (60 trees, sqrt features) | 0.9507 +/- 0.0025 |

The winner is refit on the full training split (17,752 rows) and persisted with
`joblib` together with `model_metrics.json` and a model card.

## 5. Results

Held-out test set (4,439 rows):

| Metric | Value |
|---|---|
| Accuracy | 0.9642 |
| Weighted F1 | 0.9639 |
| Macro F1 | 0.9321 |

Per class: phishing F1 0.96, safe F1 0.98, spam F1 0.79. The confusion matrix
(`docs/confusion_matrix.png`) shows the story: phishing versus safe is nearly solved
by a linear model on TF-IDF, while spam is confused with both neighbours because it
has 25 times fewer training rows and its vocabulary overlaps both.

Gold set (`tests/evaluate.py`, 20 hand-built cases, never in training):

| Slice | Result |
|---|---|
| Verdict accuracy | 19 / 20 (95%) |
| URLs | 10 / 10 |
| Emails | 9 / 10 |
| Mean keyword overlap (Jaccard) | 0.87 |

## 6. Error analysis

One case fails: `EVAL-EMAIL-009` ("GET RICH QUICK! ... secret 3-step formula ... for
FREE today only!") is labelled spam but the model returns PHISHING at 0.70. The
lexicon evidence is correct (get rich quick, secret, free, today only) - the
classifier itself leans phishing because prize/urgency wording is far more common in
the phishing class than in the 596-row spam class. Up-weighting spam (3x and 6x)
was tested: it flips this case but breaks two phishing cases and lowers overall
accuracy, so the balanced weighting was kept and the miss documented instead.

A second behaviour worth defending in the viva: `EVAL-EMAIL-004` originally landed
at 0.67 (amber, SUSPICIOUS). That is the band working as designed, but the link in
that email (`microsft-account-secure.tk`) is decisive evidence the text model cannot
see, because URLs become `<url>`. Email and SMS modes therefore also run the lexical
URL analyser over every link and raise the phishing floor to 0.80 when a
brand-impersonation signal is present. That change moved the gold set from 17/20 to
19/20 without touching the model.

## 7. Stack choices

- **TF-IDF + Logistic Regression** - best CV score, fastest to retrain, coefficients you can defend in a viva.
- **Calibrated Naive Bayes** - raw NB probabilities are unusable for a confidence band.
- **Curated lexicon for evidence** - the UI must highlight words a human can see; coefficients drift between retrains.
- **Lexical URL analyser** - the hostname, not the placeholder, carries the evidence.
- **Regex tokenisation** - no runtime asset downloads; the A/B test shows the cost is small.
- **JSON-lines logging with one `run_id`** - `grep <run_id> outputs/run_logs.jsonl` replays any scan.

## 8. Limitations and next steps

English only; phishing patterns stop at the corpus date; URL mode never visits a
link; spam recall is the weak class. Next: add a dedicated URL classifier trained on
a public phishing-URL feed, expand the spam corpus, add Arabic support, and expose a
`/predict` JSON endpoint for SOC tooling.
