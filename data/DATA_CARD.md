# Data Card - PhishGuard Phishing Detection

## 1. Source & License

- **Primary dataset:** Naser Abdullah Alam's Phishing Email Dataset (Kaggle)
- **URL:** https://www.kaggle.com/datasets/naserabdullahalam/phishing-email-dataset
- **Copy used while building this project:** a public mirror of the same corpus
  (columns `Email Text` / `Email Type`, 18,634 rows). Kaggle requires an
  authenticated download, so the mirror was used for development and the numbers
  below come from it. **Before submission, download the official archive and save
  the main CSV as `data/phishing_emails.csv`**; `train_model.py` reads either
  column naming (`text`/`label` or `Email Text`/`Email Type`) and retrains in
  about six minutes.
- **Download date (development copy):** 2026-12-01
- **License:** Kaggle page terms (research / educational use). Confirm the exact
  licence string on the dataset page when you download it.

### Secondary dataset (augmentation for the 3-class scheme)

- **Dataset:** UCI SMS Spam Collection (5,574 messages, `ham` / `spam`)
- **URL:** https://raw.githubusercontent.com/justmarkham/pycon-2016-tutorial/master/data/sms.tsv
- **License:** public domain / free for research use
- **Reason for augmentation:** the email corpus is binary (phishing / safe) while
  the brief asks for a three-way `phishing` / `spam` / `safe` verdict.

## 2. Label Scheme (CRITICAL)

- [x] **Option A - 3-class:** `phishing` / `spam` / `safe`, augmented with the SMS-spam corpus.
- [ ] Option B - 2-class

Mapping: `Phishing Email` -> phishing, `Safe Email` -> safe, SMS `spam` -> spam,
SMS `ham` -> safe.

## 3. Class Distribution

| Class | Count | % of total |
|---|---|---|
| Phishing | 6,435 | 29.0% |
| Spam | 596 | 2.7% |
| Safe | 15,160 | 68.3% |
| **Total** | **22,191** | 100% |

Spam is far below 20% of the corpus. Handling: `class_weight="balanced"` on the
winning Logistic Regression, stratified splits everywhere, and per-class
precision / recall / F1 in every report. Up-weighting spam further (3x, 6x) was
tested and made the held-out and gold-set results worse, so it was not shipped.

## 4. Cleaning Decisions

- [x] Lowercased all text
- [x] Stripped HTML tags
- [x] Replaced URLs with `<url>` (kept, not removed - URLs are a phishing signal)
- [x] Replaced email addresses with `<email>`
- [x] Replaced numbers with `<num>`
- [x] Collapsed whitespace
- [x] Removed non-printable characters
- [x] Dropped exact duplicates (2,003 rows removed)
- [x] Dropped rows with null `text` or null `label`

## 5. Split Policy

- **Strategy:** stratified train/test split, 80/20
- **Random seed:** `42` (`RANDOM_STATE` in `config.py`)
- **Train rows:** 17,752
- **Test rows:** 4,439
- **Reproducibility:** running `train_model.py` twice produces identical splits and metrics.

## 6. Demo & Evaluation Sets

- `data/samples_emails.txt` - 10 hand-curated emails (4 phishing, 3 safe, 3 ambiguous)
- `data/samples_urls.txt` - 10 hand-curated URLs (5 phishing, 5 safe)
- `tests/eval_cases.jsonl` - 20 gold cases (10 emails + 10 URLs)

De-duplication against the training corpus is enforced in `train_model.py`
(`load_gold_texts()`), and the EDA notebook reports the overlap count. One row
was removed because it matched a gold case.

## 7. Known Limitations

- Mostly English; no Arabic or other-language evaluation.
- Phishing patterns stop at the corpus publication date (no QR-code phishing, no AI-generated lure text).
- URLs in training data may be stale; URL mode uses lexical features only and never visits a link.
- Spam versus phishing overlap: promotional mail can sit in either class.
- The spam class rests on ~600 SMS messages, so spam recall is the weakest metric in the system.

## 8. Ethical Notes

- No real person's live phishing email was added to the corpus without anonymisation.
- `data/scan_history.csv` stores a 100-character snippet per scan, never the full body.
- This is a teaching project, not a production security control. False negatives are possible.
