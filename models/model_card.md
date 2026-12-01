# Model Card - PhishGuard

- **Algorithm:** logistic_regression on a TF-IDF (1-2 gram) pipeline
- **Trained:** 2026-12-01T19:46:15+00:00
- **Random state:** 42
- **Vocabulary:** 20000 features
- **Training rows / test rows:** 17752 / 4439

## Held-out test performance

| Metric | Value |
|---|---|
| Accuracy | 0.9642 |
| Weighted F1 | 0.9639 |
| Macro F1 | 0.9321 |

### Per class

| Class | Precision | Recall | F1 | Support |
|---|---|---|---|---|
| phishing | 0.968 | 0.927 | 0.947 | 1287 |
| safe | 0.965 | 0.985 | 0.975 | 3033 |
| spam | 0.902 | 0.849 | 0.874 | 119 |

## Cross-validation (weighted F1, 5-fold)

| Model | Mean | Std |
|---|---|---|
| logistic_regression | 0.9605 | 0.0013 |
| naive_bayes | 0.9507 | 0.0028 |
| random_forest | 0.9507 | 0.0025 |

## Known limits

- Trained mostly on long-form English email plus a small SMS-spam corpus.
- URL mode does not use this model: it scores lexical URL signals instead.
- Spam and phishing overlap; borderline marketing mail can land in either.
- Probabilities are calibrated for Naive Bayes only; treat confidence as a band.
