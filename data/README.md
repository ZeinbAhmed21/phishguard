# Data folder

| File | What it is | In git? |
|---|---|---|
| `phishing_emails.csv` | Primary corpus (Kaggle phishing email dataset) | no - download it yourself |
| `sms_spam.tsv` | UCI SMS Spam Collection, used for the spam class | no |
| `samples_emails.txt` | 10 demo emails from the course bundle | yes |
| `samples_urls.txt` | 10 demo URLs from the course bundle | yes |
| `DATA_CARD.md` | Source, licence, split policy and limitations | yes |
| `scan_history.csv` | Created at runtime by the app | no |

## Downloading the primary corpus

1. Open https://www.kaggle.com/datasets/naserabdullahalam/phishing-email-dataset
2. Download and unzip the archive.
3. Save the main CSV as `data/phishing_emails.csv`.

`train_model.py` detects the text and label columns automatically, so it works
with either `text`/`label` or `Email Text`/`Email Type` headers.

## Optional spam augmentation

```bash
curl -L -o data/sms_spam.tsv \
  https://raw.githubusercontent.com/justmarkham/pycon-2016-tutorial/master/data/sms.tsv
```

Without this file the model trains on the two email classes only and the UI
still works (spam simply never wins).
