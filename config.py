"""Central configuration for PhishGuard (FR-A4).

Every tunable value lives here: paths, TF-IDF settings, verdict thresholds and the
list of models we compare. Nothing that a grader might want to change after
submission should be hard-coded anywhere else.
"""
from __future__ import annotations

from pathlib import Path

# --------------------------------------------------------------------------- #
# Reproducibility
# --------------------------------------------------------------------------- #
RANDOM_STATE = 42
TEST_SIZE = 0.20
CV_FOLDS = 5

# --------------------------------------------------------------------------- #
# Paths
# --------------------------------------------------------------------------- #
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
MODELS_DIR = BASE_DIR / "models"
OUTPUTS_DIR = BASE_DIR / "outputs"
DOCS_DIR = BASE_DIR / "docs"
NOTEBOOKS_DIR = BASE_DIR / "notebooks"

DATASET_PATH = DATA_DIR / "phishing_emails.csv"          # Kaggle primary corpus
SMS_DATASET_PATH = DATA_DIR / "sms_spam.tsv"             # optional SMS augmentation
MODEL_PATH = MODELS_DIR / "phishing_model.joblib"
METRICS_PATH = MODELS_DIR / "model_metrics.json"
MODEL_CARD_PATH = MODELS_DIR / "model_card.md"
HISTORY_PATH = DATA_DIR / "scan_history.csv"
RUN_LOG_PATH = OUTPUTS_DIR / "run_logs.jsonl"
EVAL_CASES_PATH = BASE_DIR / "tests" / "eval_cases.jsonl"
EVAL_REPORT_PATH = OUTPUTS_DIR / "eval_report.json"
CONFUSION_MATRIX_PATH = DOCS_DIR / "confusion_matrix.png"
FINAL_REPORT_PATH = OUTPUTS_DIR / "final_report.md"

# --------------------------------------------------------------------------- #
# Feature engineering (FR-D1)
# --------------------------------------------------------------------------- #
TFIDF_PARAMS = {
    "ngram_range": (1, 2),
    "min_df": 2,
    "max_df": 0.95,
    "max_features": 20_000,
    "sublinear_tf": True,
    "strip_accents": "unicode",
    "lowercase": False,          # utils/preprocess.py already lowercases
    "token_pattern": r"[^\s]+",  # tokens come pre-split from preprocess()
}

# --------------------------------------------------------------------------- #
# Model comparison (FR-E1)
# --------------------------------------------------------------------------- #
MODEL_NAMES = ["logistic_regression", "naive_bayes", "random_forest"]
MODEL_GRID = {
    "logistic_regression": {"max_iter": 1000, "C": 1.0, "class_weight": "balanced",
                            "solver": "liblinear"},
    "naive_bayes": {"alpha": 0.1},
    "random_forest": {"n_estimators": 60, "max_features": "sqrt",
                      "class_weight": "balanced_subsample", "n_jobs": -1},
}

# --------------------------------------------------------------------------- #
# Verdicts (FR-F4)
# --------------------------------------------------------------------------- #
CLASSES = ["phishing", "safe", "spam"]        # fixed probability column order
PHISHING_THRESHOLD = 0.70                     # >= -> PHISHING (red)
SUSPICIOUS_THRESHOLD = 0.50                   # >= -> SUSPICIOUS (amber)
SPAM_THRESHOLD = 0.70

VERDICT_COLORS = {"PHISHING": "#ff4d6d", "SUSPICIOUS": "#ffc247",
                  "SPAM": "#ff9a5c", "SAFE": "#35e59b"}

# --------------------------------------------------------------------------- #
# Input handling (FR-F6)
# --------------------------------------------------------------------------- #
MIN_INPUT_CHARS = 10
MAX_INPUT_CHARS = 20_000
SNIPPET_CHARS = 100
HISTORY_MAX_ROWS = 100

# --------------------------------------------------------------------------- #
# URL lexical scoring (FR-F7)
# --------------------------------------------------------------------------- #
# A URL is treated as phishing when it carries at least one "brand" signal and
# one "structural" signal, which is how real typosquat / subdomain-spoof links
# look. Single weak signals only raise the verdict to SUSPICIOUS.
URL_STRONG_SIGNALS = ("typosquat", "brand-lookalike", "subdomain-spoof",
                      "brand-in-subdomain", "ip-host")
URL_SUPPORT_SIGNALS = ("suspicious-tld", "no-https", "hyphen-heavy",
                       "login-path", "urgency-in-host")

# An email or SMS that links to a brand-impersonating host is treated as phishing
# even when the body alone is only mildly suspicious.
URL_EVIDENCE_FLOOR = 0.80
URL_EVIDENCE_MIN_TEXT_PHISHING = 0.30
