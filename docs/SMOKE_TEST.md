# Smoke Test — PhishGuard

> A 5-minute test a grader (or any stranger) can run on a clean machine to verify the project works end-to-end. If any step below fails, the project fails this requirement.

---

## 0. Prerequisites

- Python 3.10 or higher installed
- `git` installed
- Internet access (for the initial dependency install and NLTK data download)
- ~500 MB free disk space

---

## 1. Clone the Repository

```bash
git clone <repo-url> phishguard
cd phishguard
```

Expected: the folder structure matches the tree in the project README.

---

## 2. Create a Virtual Environment and Install Dependencies

```bash
python -m venv .venv

# macOS / Linux:
source .venv/bin/activate

# Windows:
.venv\Scripts\activate

pip install -r requirements.txt
```

Expected: install completes without errors. NLTK auto-downloads `punkt` and `stopwords` on first use of the preprocessing module.

---

## 3. Place the Kaggle Dataset

Download the dataset from
https://www.kaggle.com/datasets/naserabdullahalam/phishing-email-dataset
and place the main CSV at:

```
data/phishing_emails.csv
```

Expected: the path matches what `config.py` references.

---

## 4. Train the Model

```bash
python train_model.py
```

Expected:
- Console prints a CV comparison table for Logistic Regression, Multinomial NB, and Random Forest.
- A winner is selected based on weighted F1.
- The following files are written:
  - `models/phishing_model.joblib`
  - `models/model_metrics.json`
  - `models/model_card.md`
  - `docs/confusion_matrix.png`
- Total training time: under 10 minutes on a normal laptop.

---

## 5. Run the Evaluation Script

```bash
python tests/evaluate.py
```

Expected:
- `tests/evaluate.py` reads `tests/eval_cases.jsonl` (20 gold cases).
- Runs each case through `predict()`.
- Writes `outputs/eval_report.json` containing:
  - Per-case predicted verdict, expected verdict, pass/fail.
  - Overall verdict accuracy.
  - Sklearn classification report (precision, recall, F1, support) per class.
  - Confusion matrix as a 2D array.
  - Keyword overlap score (mean Jaccard between predicted and expected keywords).

Output should look roughly like:

```
Verdict accuracy: 17 / 20 (85.0%)
Macro F1: 0.84
Keyword overlap (mean Jaccard): 0.62
Report written to outputs/eval_report.json
```

---

## 6. Launch the Streamlit App

```bash
streamlit run app.py
```

Expected:
- Browser opens at `http://localhost:8501`.
- Dark cybersecurity theme is applied.
- Sidebar shows four pages: Scanner, Dashboard, History, About.
- Sidebar indicator shows "model loaded ✓" and the test F1.

---

## 7. Demo the Three Modes

In the Scanner page, run these three inputs in order:

| # | Mode | Input source | Expected verdict |
|---|---|---|---|
| 1 | Email | Paste the first PHISHING block from `data/samples_emails.txt` | **PHISHING** (red), ≥ 80% confidence, keywords highlighted |
| 2 | SMS | Paste the SPAM example from `EVAL-EMAIL-003` | **SPAM** (or PHISHING if 2-class), keywords highlighted |
| 3 | URL | Paste `http://paypa1-secure-login.com/verify` | **PHISHING** (red), suspicious signals visible |

---

## 8. Verify the Dashboard

After the three scans above:

- Total scans = 3
- Phishing % > 0
- Pie chart shows verdict distribution
- Line chart shows today's scans

---

## 9. Verify the History Page

- Table shows all 3 scans, most recent first.
- "Download CSV" button works.
- "Clear history" button asks for confirmation before deleting.

---

## 10. Edge-Case Robustness

These must not crash the app:

- Paste an empty input → friendly "Please enter some text" message.
- Paste a 5-character input → "Too short to classify reliably" message.
- Paste a 50,000-character input → truncated with a visible notice.
- Paste an email with literal `<script>alert(1)</script>` → renders as escaped text, no script execution.

---

## Pass Criteria

All ten steps complete without manual intervention or stack traces. If any single step fails, the project does not meet `FR-J7`.
