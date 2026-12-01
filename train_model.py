"""Offline training pipeline for PhishGuard (FR-B1 - FR-E7).

Run `python train_model.py`. It loads the corpus, cleans and de-duplicates it,
trains three classical classifiers on one TF-IDF pipeline, compares them with
5-fold stratified CV on weighted F1, refits the winner on the full training split
and writes models/phishing_model.joblib + models/model_metrics.json +
models/model_card.md + docs/confusion_matrix.png.
"""
from __future__ import annotations

import argparse
import json
import re
import time
from datetime import datetime, timezone
from pathlib import Path

import joblib
import matplotlib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, classification_report,
                             confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402  (after backend selection)

import config  # noqa: E402
from utils.preprocess import preprocess  # noqa: E402

TEXT_CANDIDATES = ["Email Text", "text", "body", "Email Body", "message", "content"]
LABEL_CANDIDATES = ["Email Type", "label", "Label", "type", "category", "Category"]


# --------------------------------------------------------------------------- #
# Data loading
# --------------------------------------------------------------------------- #
def normalise_label(value) -> str | None:
    """Map any of the dataset's label spellings onto our three classes."""
    if value is None:
        return None
    if isinstance(value, (int, np.integer)):
        return "phishing" if int(value) == 1 else "safe"
    text = str(value).strip().lower()
    if text in {"1", "true"}:
        return "phishing"
    if text in {"0", "false"}:
        return "safe"
    if "phish" in text:
        return "phishing"
    if "spam" in text:
        return "spam"
    if any(word in text for word in ("safe", "legit", "ham", "benign", "normal")):
        return "safe"
    return None


def _pick_column(columns, candidates) -> str:
    lowered = {str(c).strip().lower(): c for c in columns}
    for candidate in candidates:
        if candidate.lower() in lowered:
            return lowered[candidate.lower()]
    raise KeyError(f"None of {candidates} found in columns {list(columns)}")


def load_primary_dataset(path=config.DATASET_PATH) -> pd.DataFrame:
    """Read the Kaggle corpus and return a two-column frame (text, label)."""
    if not path.exists():
        raise FileNotFoundError(
            f"{path} is missing. Download the Kaggle phishing dataset and save the "
            "main CSV as data/phishing_emails.csv (see data/README.md)."
        )
    frame = pd.read_csv(path, low_memory=False)
    text_col = _pick_column(frame.columns, TEXT_CANDIDATES)
    label_col = _pick_column(frame.columns, LABEL_CANDIDATES)
    frame = frame[[text_col, label_col]].rename(columns={text_col: "text", label_col: "label"})
    frame["label"] = frame["label"].map(normalise_label)
    frame["source"] = "kaggle_phishing_email"
    return frame.dropna(subset=["text", "label"])


def load_sms_dataset(path=config.SMS_DATASET_PATH) -> pd.DataFrame:
    """Optional 3-class augmentation with the UCI SMS Spam Collection."""
    if not path.exists():
        return pd.DataFrame(columns=["text", "label", "source"])
    frame = pd.read_csv(path, sep="\t", header=None, names=["label", "text"],
                        quoting=3, on_bad_lines="skip")
    frame["label"] = frame["label"].map(normalise_label)
    frame["source"] = "uci_sms_spam"
    return frame.dropna(subset=["text", "label"])


def load_gold_texts() -> set[str]:
    """Every eval / demo input, so none of them can leak into training (FR-B5)."""
    gold: set[str] = set()
    if config.EVAL_CASES_PATH.exists():
        for line in config.EVAL_CASES_PATH.read_text(encoding="utf-8").splitlines():
            if line.strip():
                gold.add(preprocess(json.loads(line)["input"]))
    for name in ("samples_emails.txt", "samples_urls.txt"):
        path = config.DATA_DIR / name
        if not path.exists():
            continue
        for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8")):
            block = "\n".join(l for l in block.splitlines() if not l.strip().startswith("#"))
            if len(block.strip()) > 40:
                gold.add(preprocess(block))
    return gold


def build_dataset() -> tuple[pd.DataFrame, dict]:
    """Load, clean, de-duplicate and report on the corpus."""
    primary = load_primary_dataset()
    sms = load_sms_dataset()
    frame = pd.concat([primary, sms], ignore_index=True)
    raw_rows = len(frame)

    frame["text"] = frame["text"].astype(str)
    frame["clean"] = frame["text"].map(preprocess)
    frame = frame[frame["clean"].str.len() > 0]

    before_dedup = len(frame)
    frame = frame.drop_duplicates(subset=["clean"]).reset_index(drop=True)
    duplicates_removed = before_dedup - len(frame)

    gold = load_gold_texts()
    leaked = frame["clean"].isin(gold).sum()
    frame = frame[~frame["clean"].isin(gold)].reset_index(drop=True)

    info = {
        "primary_rows": int(len(primary)),
        "sms_rows": int(len(sms)),
        "rows_loaded": int(raw_rows),
        "duplicates_removed": int(duplicates_removed),
        "gold_overlap_removed": int(leaked),
        "rows_used": int(len(frame)),
        "class_counts": {k: int(v) for k, v in frame["label"].value_counts().items()},
    }
    return frame, info


# --------------------------------------------------------------------------- #
# Models
# --------------------------------------------------------------------------- #
def build_pipeline(name: str) -> Pipeline:
    """One TF-IDF step plus one classifier, wrapped so inference never refits."""
    vectorizer = TfidfVectorizer(preprocessor=preprocess, **config.TFIDF_PARAMS)
    params = config.MODEL_GRID[name]
    if name == "logistic_regression":
        clf = LogisticRegression(random_state=config.RANDOM_STATE, **params)
    elif name == "naive_bayes":
        # FR-F3: raw NB probabilities are unreliable, so calibrate them.
        clf = CalibratedClassifierCV(MultinomialNB(**params), cv=3, method="sigmoid")
    elif name == "random_forest":
        clf = RandomForestClassifier(random_state=config.RANDOM_STATE, **params)
    else:
        raise ValueError(f"Unknown model {name}")
    return Pipeline([("tfidf", vectorizer), ("clf", clf)])


def evaluate(y_true, y_pred, labels) -> dict:
    precision, recall, f1, support = precision_recall_fscore_support(
        y_true, y_pred, labels=labels, zero_division=0)
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "weighted_f1": float(f1_score(y_true, y_pred, average="weighted", zero_division=0)),
        "per_class": {
            label: {"precision": float(precision[i]), "recall": float(recall[i]),
                    "f1": float(f1[i]), "support": int(support[i])}
            for i, label in enumerate(labels)
        },
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=labels).tolist(),
        "labels": list(labels),
        "classification_report": classification_report(y_true, y_pred, labels=labels,
                                                       zero_division=0, output_dict=True),
    }


def plot_confusion(matrix, labels, path=config.CONFUSION_MATRIX_PATH) -> None:
    row_sums = np.array(matrix).sum(axis=1, keepdims=True)
    normalised = np.divide(matrix, row_sums, out=np.zeros_like(matrix, dtype=float),
                           where=row_sums != 0)
    plt.figure(figsize=(6.4, 5.2))
    plt.imshow(normalised, cmap="Greens", vmin=0, vmax=1)
    plt.title("PhishGuard - confusion matrix (row-normalised)")
    plt.colorbar(fraction=0.046, pad=0.04)
    plt.xticks(range(len(labels)), labels)
    plt.yticks(range(len(labels)), labels)
    plt.xlabel("Predicted")
    plt.ylabel("Actual")
    for i in range(len(labels)):
        for j in range(len(labels)):
            plt.text(j, i, f"{normalised[i, j]:.2f}\n({matrix[i][j]})", ha="center",
                     va="center", color="#0b1a10", fontsize=9)
    plt.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    plt.savefig(path, dpi=160)
    plt.close()


def run_cv(x_train, y_train) -> dict:
    """5-fold stratified CV on the training split, weighted F1 (FR-E2)."""
    cv = StratifiedKFold(n_splits=config.CV_FOLDS, shuffle=True,
                         random_state=config.RANDOM_STATE)
    cv_results: dict[str, dict] = {}
    print("\n5-fold stratified CV on the training split (weighted F1)")
    print(f"{'model':22s} {'mean':>7s} {'std':>7s} {'seconds':>8s}")
    for name in config.MODEL_NAMES:
        tick = time.time()
        scores = cross_val_score(build_pipeline(name), x_train, y_train, cv=cv,
                                 scoring="f1_weighted", n_jobs=1)
        cv_results[name] = {"mean": float(scores.mean()), "std": float(scores.std()),
                            "folds": [float(s) for s in scores],
                            "seconds": round(time.time() - tick, 1)}
        print(f"{name:22s} {scores.mean():7.4f} {scores.std():7.4f} "
              f"{cv_results[name]['seconds']:8.1f}")
    return cv_results


def main(cv_results: dict | None = None) -> dict:
    started = time.time()
    frame, info = build_dataset()
    labels = [c for c in config.CLASSES if c in set(frame["label"])]

    x_train, x_test, y_train, y_test = train_test_split(
        frame["text"], frame["label"], test_size=config.TEST_SIZE,
        random_state=config.RANDOM_STATE, stratify=frame["label"])
    info["train_rows"] = int(len(x_train))
    info["test_rows"] = int(len(x_test))
    print(f"Rows used: {info['rows_used']} | train {len(x_train)} | test {len(x_test)}")
    print("Class counts:", info["class_counts"])

    if cv_results is None:
        cv_results = run_cv(x_train, y_train)
    else:
        print("\nReusing cached 5-fold CV scores (same folds, same random state)")
        print(f"{'model':22s} {'mean':>7s} {'std':>7s}")
        for name, row in cv_results.items():
            print(f"{name:22s} {row['mean']:7.4f} {row['std']:7.4f}")

    winner = max(cv_results, key=lambda n: cv_results[n]["mean"])
    print(f"\nWinner by CV weighted F1: {winner}")

    pipeline = build_pipeline(winner)
    pipeline.fit(x_train, y_train)
    predictions = pipeline.predict(x_test)
    test_metrics = evaluate(y_test, predictions, labels)
    print(f"Held-out accuracy {test_metrics['accuracy']:.4f} | "
          f"weighted F1 {test_metrics['weighted_f1']:.4f} | "
          f"macro F1 {test_metrics['macro_f1']:.4f}")

    plot_confusion(test_metrics["confusion_matrix"], labels)

    vectorizer = pipeline.named_steps["tfidf"]
    metrics = {
        "winner": winner,
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "random_state": config.RANDOM_STATE,
        "dataset": info,
        "cv": cv_results,
        "test": test_metrics,
        "tfidf": {"vocab_size": int(len(vectorizer.vocabulary_)),
                  "params": {k: (list(v) if isinstance(v, tuple) else v)
                             for k, v in config.TFIDF_PARAMS.items()}},
        "model_params": {k: v for k, v in config.MODEL_GRID[winner].items()},
        "thresholds": {"phishing": config.PHISHING_THRESHOLD,
                       "suspicious": config.SUSPICIOUS_THRESHOLD,
                       "spam": config.SPAM_THRESHOLD},
        "training_seconds": round(time.time() - started, 1),
    }

    config.MODELS_DIR.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "classes": labels, "model_name": winner,
                 "trained_at": metrics["trained_at"]}, config.MODEL_PATH)
    config.METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    write_model_card(metrics)
    print(f"\nSaved {config.MODEL_PATH.name}, {config.METRICS_PATH.name}, "
          f"model_card.md and docs/confusion_matrix.png in {metrics['training_seconds']}s")
    return metrics


def write_model_card(metrics: dict) -> None:
    test = metrics["test"]
    lines = [
        "# Model Card - PhishGuard",
        "",
        f"- **Algorithm:** {metrics['winner']} on a TF-IDF (1-2 gram) pipeline",
        f"- **Trained:** {metrics['trained_at']}",
        f"- **Random state:** {metrics['random_state']}",
        f"- **Vocabulary:** {metrics['tfidf']['vocab_size']} features",
        f"- **Training rows / test rows:** {metrics['dataset']['train_rows']} / "
        f"{metrics['dataset']['test_rows']}",
        "",
        "## Held-out test performance",
        "",
        "| Metric | Value |",
        "|---|---|",
        f"| Accuracy | {test['accuracy']:.4f} |",
        f"| Weighted F1 | {test['weighted_f1']:.4f} |",
        f"| Macro F1 | {test['macro_f1']:.4f} |",
        "",
        "### Per class",
        "",
        "| Class | Precision | Recall | F1 | Support |",
        "|---|---|---|---|---|",
    ]
    for label, row in test["per_class"].items():
        lines.append(f"| {label} | {row['precision']:.3f} | {row['recall']:.3f} | "
                     f"{row['f1']:.3f} | {row['support']} |")
    lines += [
        "",
        "## Cross-validation (weighted F1, 5-fold)",
        "",
        "| Model | Mean | Std |",
        "|---|---|---|",
    ]
    for name, row in metrics["cv"].items():
        lines.append(f"| {name} | {row['mean']:.4f} | {row['std']:.4f} |")
    lines += [
        "",
        "## Known limits",
        "",
        "- Trained mostly on long-form English email plus a small SMS-spam corpus.",
        "- URL mode does not use this model: it scores lexical URL signals instead.",
        "- Spam and phishing overlap; borderline marketing mail can land in either.",
        "- Probabilities are calibrated for Naive Bayes only; treat confidence as a band.",
        "",
    ]
    config.MODEL_CARD_PATH.write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train the PhishGuard classifier.")
    parser.add_argument("--cv-cache", type=Path, default=None,
                        help="reuse a JSON file of CV scores instead of recomputing them")
    args = parser.parse_args()
    cached = json.loads(args.cv_cache.read_text()) if args.cv_cache else None
    main(cached)
