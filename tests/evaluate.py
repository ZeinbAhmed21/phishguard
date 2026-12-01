"""Gold-set evaluation for PhishGuard (FR-J1 - FR-J6).

Run `python tests/evaluate.py`. Reads tests/eval_cases.jsonl, pushes every case
through utils.predict.predict(), and writes outputs/eval_report.json with:
overall verdict accuracy, the sklearn classification report, the confusion
matrix, per-mode metrics, the keyword-overlap (Jaccard) score, per-case detail
and an error-analysis section.
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import config  # noqa: E402
from utils.predict import load_model, predict  # noqa: E402

TOKEN_RE = re.compile(r"[a-z0-9]+")
VERDICT_TO_CLASS = {"PHISHING": "phishing", "SPAM": "spam", "SAFE": "safe",
                    "SUSPICIOUS": "suspicious"}


def tokenize(text: str) -> set[str]:
    """Lowercase word tokens, so 'click here' and 'click here.' compare equal."""
    return set(TOKEN_RE.findall(str(text).lower()))


def jaccard(a: set[str], b: set[str]) -> float:
    if not a and not b:
        return 1.0
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def load_cases(path=config.EVAL_CASES_PATH) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()
            if line.strip()]


def per_mode_metrics(results: list[dict]) -> dict:
    modes: dict[str, dict] = {}
    for mode in sorted({r["mode"] for r in results}):
        subset = [r for r in results if r["mode"] == mode]
        correct = sum(1 for r in subset if r["pass"])
        overlaps = [r["keyword_overlap"] for r in subset]
        modes[mode] = {
            "cases": len(subset),
            "correct": correct,
            "accuracy": round(correct / len(subset), 4),
            "mean_keyword_overlap": round(sum(overlaps) / len(overlaps), 4),
        }
    return modes


def build_report(results: list[dict]) -> dict:
    from sklearn.metrics import classification_report, confusion_matrix

    expected = [r["expected_verdict"] for r in results]
    predicted = [r["predicted_class"] for r in results]
    labels = [label for label in ("phishing", "spam", "safe", "suspicious")
              if label in set(expected) | set(predicted)]
    correct = sum(1 for r in results if r["pass"])

    report = {
        "cases": len(results),
        "correct": correct,
        "verdict_accuracy": round(correct / len(results), 4),
        "labels": labels,
        "confusion_matrix": confusion_matrix(expected, predicted, labels=labels).tolist(),
        "classification_report": classification_report(
            expected, predicted, labels=labels, zero_division=0, output_dict=True),
        "per_mode": per_mode_metrics(results),
        "keyword_overlap_mean": round(
            sum(r["keyword_overlap"] for r in results) / len(results), 4),
        "cases_detail": results,
        "error_analysis": [
            {
                "id": r["id"], "mode": r["mode"], "input": r["input"],
                "expected": r["expected_verdict"], "predicted": r["predicted_class"],
                "verdict": r["verdict"], "confidence": r["confidence"],
                "probabilities": r["probabilities"],
                "hypothesis": r["error_hypothesis"],
            }
            for r in results if not r["pass"]
        ],
    }
    return report


def hypothesise(result: dict) -> str | None:
    """One-sentence explanation for a miss, used in the error-analysis section."""
    if result["pass"]:
        return None
    expected, predicted = result["expected_verdict"], result["predicted_class"]
    if predicted == "suspicious":
        return ("Confidence landed in the amber band (0.50-0.70), so the UI "
                "downgraded a correct-looking call to SUSPICIOUS.")
    if expected == "spam" and predicted == "phishing":
        return ("Prize / urgency wording overlaps with phishing vocabulary; the "
                "model has far fewer spam examples than phishing ones.")
    if expected == "phishing" and predicted == "safe":
        return ("Text lacks the lexicon phrases the model associates with phishing; "
                "the link evidence may be masked by the <url> placeholder.")
    return f"Model leaned {predicted} on a case labelled {expected}."


def main() -> dict:
    load_model()
    cases = load_cases()
    results = []
    for case in cases:
        out = predict(case["input"], mode=case["mode"], write_log=False)
        predicted_class = VERDICT_TO_CLASS.get(out["verdict"], out["label"])
        overlap = jaccard(tokenize(" ".join(case["expected_keywords"])),
                          tokenize(" ".join(out["keywords"])))
        row = {
            "id": case["id"], "mode": case["mode"], "input": case["input"],
            "expected_verdict": case["expected_verdict"],
            "predicted_class": predicted_class,
            "verdict": out["verdict"],
            "confidence": out["confidence"],
            "probabilities": out["probabilities"],
            "predicted_keywords": out["keywords"],
            "expected_keywords": case["expected_keywords"],
            "keyword_overlap": round(overlap, 4),
            "pass": predicted_class == case["expected_verdict"],
        }
        row["error_hypothesis"] = hypothesise(row)
        results.append(row)

    report = build_report(results)
    config.OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    config.EVAL_REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")

    print(f"Verdict accuracy: {report['correct']} / {report['cases']} "
          f"({report['verdict_accuracy'] * 100:.1f}%)")
    print(f"Macro F1: {report['classification_report'].get('macro avg', {}).get('f1-score', 0):.4f}")
    print(f"Keyword overlap (mean Jaccard): {report['keyword_overlap_mean']:.4f}")
    for mode, stats in report["per_mode"].items():
        print(f"  {mode:6s} accuracy {stats['accuracy']:.2f} | overlap "
              f"{stats['mean_keyword_overlap']:.2f} | cases {stats['cases']}")
    if report["error_analysis"]:
        print("Misses:", ", ".join(e["id"] for e in report["error_analysis"]))
    print(f"Report written to {config.EVAL_REPORT_PATH}")
    return report


if __name__ == "__main__":
    main()
