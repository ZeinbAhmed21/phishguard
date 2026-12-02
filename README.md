# PhishGuard

<p><img src="https://img.shields.io/badge/Python-3776AB?style=flat-square&labelColor=2b2b2b&logo=python&logoColor=white" alt="Python">
<img src="https://img.shields.io/badge/scikit--learn-F7931E?style=flat-square&labelColor=2b2b2b&logo=scikitlearn&logoColor=white" alt="scikit--learn">
<img src="https://img.shields.io/badge/Streamlit-FF4B4B?style=flat-square&labelColor=2b2b2b&logo=streamlit&logoColor=white" alt="Streamlit">
<img src="https://img.shields.io/badge/NLP-6f42c1?style=flat-square&labelColor=2b2b2b" alt="NLP"></p>

**Paste a suspicious email, SMS or URL - get a verdict, a confidence score and the exact words that drove the call.**

A classical-ML phishing triage app built with Python, scikit-learn and Streamlit.
Graduation project for the Sprints AI & Machine Learning Boot Camp (Sprint 3 - Agentic AI).

![Scanner](docs/ui_scanner.png)
![Dashboard](docs/ui_dashboard.png)
![History](docs/ui_history.png)

## Overview

PhishGuard has three input modes (Email, SMS, URL) and three verdict bands
(PHISHING >= 0.70, SUSPICIOUS 0.50-0.70, SAFE < 0.50). Every verdict comes with
evidence: the suspicious tokens highlighted inside the input, the per-class
probabilities on demand, and - for URLs - the lexical signals that fired
(typosquat, subdomain spoof, IP host, suspicious TLD, hyphen-heavy host).
Every scan is written to a CSV history (100-character snippet only) and to a
structured JSON log under a single `run_id`.

## Quick Start (5 commands)

```bash
git clone <repo-url> phishguard && cd phishguard
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python train_model.py        # ~6 min on a laptop; needs data/phishing_emails.csv
streamlit run app.py         # opens http://localhost:8501
```

A trained model ships in `models/phishing_model.joblib`, so you can skip training
and go straight to `streamlit run app.py`. The app shows `model not found` with
instructions if the artefact is missing.

## Results

| Metric | Value |
|---|---|
| 5-fold CV weighted F1 (winner: Logistic Regression) | **0.9605** +/- 0.0013 |
| Held-out accuracy | **0.9642** |
| Held-out weighted F1 | **0.9639** |
| Held-out macro F1 | **0.9321** |
| Gold set: verdict accuracy | **19/20 (95%)** |
| Gold set: URLs | 10/10 |
| Gold set: mean keyword overlap (Jaccard) | 0.87 |

Model comparison (5-fold stratified CV, weighted F1):

| Model | Mean | Std |
|---|---|---|
| Logistic Regression | 0.9605 | 0.0013 |
| Naive Bayes (calibrated) | 0.9507 | 0.0028 |
| Random Forest | 0.9507 | 0.0025 |

## Architecture

![Architecture](docs/architecture.png)

Prediction flow: `clean_text()` -> TF-IDF (1-2 grams, 20k features) -> Logistic
Regression -> probability bands -> lexicon evidence + URL signals -> history CSV
+ `run_id` log line.

## Project structure

```
phishguard/
├── app.py                  entry point (streamlit run app.py)
├── config.py               every tunable value in one place
├── train_model.py          training + CV comparison + artefacts
├── app/                    Streamlit pages (scanner, dashboard, history, about, theme)
├── utils/                  preprocess, lexicon, url_features, predict, storage, logging
├── tests/                  evaluate.py + eval_cases.jsonl (20 gold cases)
├── notebooks/              01_eda, 02_preprocessing, 03_model_comparison (executed)
├── data/                   DATA_CARD, samples, dataset (not in git)
├── models/                 phishing_model.joblib, model_metrics.json, model_card.md
├── outputs/                eval_report.json, run_logs.jsonl, final_report.md
└── docs/                   architecture, screenshots, confusion matrix, deck, demo, SMOKE_TEST
```

## Stack choices (and why)

- **TF-IDF + Logistic Regression** - fast to train, inspectable coefficients, and it beat Random Forest and Naive Bayes on CV while costing a fraction of the training time.
- **Regex tokenisation instead of NLTK/spaCy** - a fresh clone can train and predict with zero downloaded assets; the grader never waits for `punkt`. The trade-off is no true lemmatisation, which the A/B test in `notebooks/02_preprocessing.ipynb` shows costs very little here.
- **Calibrated Naive Bayes** - raw NB probabilities are unusable for a confidence band, so it is wrapped in `CalibratedClassifierCV`.
- **Curated lexicon for evidence** - the UI must highlight words a human can see. Model coefficients drift between retrains; the lexicon does not.
- **Lexical URL analyser** - the text model only ever sees a `<url>` placeholder, so URL mode scores the hostname itself (typosquat, subdomain spoof, IP host, TLD, hyphens) and email mode boosts its verdict when a link carries a brand-impersonation signal.
- **Streamlit + CSS injection** - the dark theme lives in `.streamlit/config.toml` plus `app/theme.py`; no custom frontend build.
- **JSON-lines logging** - `grep <run_id> outputs/run_logs.jsonl` replays one scan end to end.

## Known limitations

- English only; trained on patterns up to the corpus publication date.
- Spam recall is the weak spot (~600 training examples); a spam case can be called PHISHING.
- URL mode never visits a link - a live, clean-looking domain can still be phishing.
- Confidence is a band, not a calibrated probability, except for the Naive Bayes variant.
- Teaching project, not a production security control.

## Evaluation and demo assets

- `python tests/evaluate.py` -> `outputs/eval_report.json` (per-case detail + error analysis)
- `docs/SMOKE_TEST.md` - the grader's ten-step script
- `docs/DEMO_SCRIPT.md` - the 4-minute viva walkthrough
- `docs/demo.mp4` / `docs/demo.gif` - 16-second walkthrough of the four pages
- `docs/PhishGuard_Presentation.pptx` - 10 slides
- `outputs/final_report.md` - 3-page report

## Author

Zeinab Ahmed - Faculty of Computers & Information, Helwan National University.
