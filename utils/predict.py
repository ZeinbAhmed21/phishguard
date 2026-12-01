"""Single prediction entry point (FR-F1 - FR-F7).

``predict(text, mode)`` is the only function the app and the evaluation script
call. It loads the trained pipeline once, runs the shared preprocessing, maps
probabilities to the three verdict bands, extracts the evidence keywords and
writes one structured log line per stage under a single run_id.
"""
from __future__ import annotations

import re
import uuid
from pathlib import Path

import joblib

import config
from utils.lexicon import find_keywords
from utils.logging_setup import log_event
from utils.preprocess import preprocess
from utils.url_features import analyse_url

MODEL: dict | None = None

# Which lexical signals the UI shows first when a URL trips several of them.
URL_SIGNAL_PRIORITY = [
    "typosquat", "subdomain-spoof", "ip-host", "brand-in-subdomain",
    "brand-lookalike", "suspicious-tld", "hyphen-heavy", "login-path",
    "no-https", "urgency-in-host",
]
MAX_URL_KEYWORDS = 3

URL_RE = re.compile(r"(?i)\b(?:https?://|www\.)\S+")


def load_model(model_path: Path | None = None) -> dict:
    """Load and cache the trained artefact (FR-F2)."""
    global MODEL
    if MODEL is None:
        path = Path(model_path) if model_path else config.MODEL_PATH
        if not path.exists():
            raise FileNotFoundError(
                f"Model not found at {path}. Run `python train_model.py` first."
            )
        MODEL = joblib.load(path)
    return MODEL


def reset_model_cache() -> None:
    """Drop the cached model (used by tests and after retraining)."""
    global MODEL
    MODEL = None


def _verdict_from_probs(probs: dict[str, float]) -> tuple[str, float]:
    """Map class probabilities onto the three verdict bands (FR-F4)."""
    p_phish = probs.get("phishing", 0.0)
    p_spam = probs.get("spam", 0.0)
    p_safe = probs.get("safe", 0.0)

    if p_phish >= config.PHISHING_THRESHOLD:
        return "PHISHING", p_phish
    if p_spam >= config.SPAM_THRESHOLD:
        return "SPAM", p_spam
    if p_phish >= config.SUSPICIOUS_THRESHOLD:
        return "SUSPICIOUS", p_phish
    if p_spam >= config.SUSPICIOUS_THRESHOLD:
        return "SUSPICIOUS", p_spam
    return "SAFE", p_safe


def _url_evidence(text: str) -> list[dict]:
    """Lexical signals from every link inside an email or SMS body.

    The text model only sees a <url> placeholder, so the hostname evidence is
    scored separately and shown in the UI next to the verdict.
    """
    evidence: list[dict] = []
    seen: set[tuple[str, str]] = set()
    for raw in URL_RE.findall(str(text)):
        analysis = analyse_url(raw.rstrip(".,;)]}\u00bb\"\'"))
        for item in analysis["details"]:
            key = (item["name"], item["detail"])
            if key not in seen:
                seen.add(key)
                evidence.append(item)
    return evidence


def _boost_for_url_evidence(probs: dict[str, float], evidence: list[dict]) -> dict[str, float]:
    """Raise phishing probability when a link carries a brand-impersonation signal."""
    names = {item["name"] for item in evidence}
    strong = names & set(config.URL_STRONG_SIGNALS)
    if not strong or probs.get("phishing", 0.0) < config.URL_EVIDENCE_MIN_TEXT_PHISHING:
        return probs
    floor = config.URL_EVIDENCE_FLOOR
    if probs["phishing"] >= floor:
        return probs
    others = {k: v for k, v in probs.items() if k != "phishing"}
    total = sum(others.values()) or 1.0
    scale = (1.0 - floor) / total
    boosted = {"phishing": floor}
    boosted.update({k: round(v * scale, 4) for k, v in others.items()})
    return boosted


def _url_prediction(text: str, run_id: str, write_log: bool = True) -> dict:
    """Lexical-only decision for URL mode, with the signals as evidence."""
    analysis = analyse_url(text)
    signals = analysis["signals"]
    ranked = [s for s in URL_SIGNAL_PRIORITY if s in signals]
    ranked += [s for s in signals if s not in ranked]
    keywords = ranked[:MAX_URL_KEYWORDS]

    strong = [s for s in signals if s in config.URL_STRONG_SIGNALS]
    support = [s for s in signals if s in config.URL_SUPPORT_SIGNALS]

    if strong and (support or len(strong) >= 2):
        verdict = "PHISHING"
        confidence = min(0.99, 0.70 + 0.05 * len(signals))
    elif strong or support:
        verdict = "SUSPICIOUS"
        confidence = 0.55
    else:
        verdict = "SAFE"
        confidence = 0.90

    probs = {"phishing": 0.0, "safe": 0.0, "spam": 0.02}
    if verdict == "SAFE":
        probs["safe"] = confidence
        probs["phishing"] = round(1 - confidence - 0.02, 4)
    else:
        probs["phishing"] = confidence
        probs["safe"] = round(max(0.0, 1 - confidence - 0.02), 4)

    if write_log:
        log_event("prediction", run_id=run_id, mode="url", verdict=verdict,
                  signals=keywords, host=analysis["host"])
    return {
        "label": "phishing" if verdict == "PHISHING" else ("safe" if verdict == "SAFE" else "phishing"),
        "verdict": verdict,
        "confidence": round(float(confidence), 4),
        "probabilities": probs,
        "keywords": keywords,
        "signals": analysis["details"],
        "cleaned": preprocess(text),
        "run_id": run_id,
        "mode": "url",
    }


def predict(text: str, mode: str = "email", model: dict | None = None,
            write_log: bool = True) -> dict:
    """Classify one email, SMS message or URL.

    Returns a dict with ``label`` (winning class), ``verdict`` (three-band UI
    label), ``confidence``, ``probabilities``, ``keywords``, ``cleaned`` and
    ``run_id``.
    """
    run_id = str(uuid.uuid4())
    text = "" if text is None else str(text)
    mode = (mode or "email").lower()

    if write_log:
        log_event("input_received", run_id=run_id, mode=mode, length=len(text))

    if mode == "url":
        return _url_prediction(text, run_id, write_log)

    cleaned = preprocess(text)
    if write_log:
        log_event("preprocessing_done", run_id=run_id, cleaned_length=len(cleaned),
                  tokens=len(cleaned.split()))

    artefact = model or load_model()
    pipeline = artefact["pipeline"] if isinstance(artefact, dict) else artefact

    proba = pipeline.predict_proba([cleaned])[0]
    classes = list(pipeline.classes_)
    probs = {cls: round(float(p), 4) for cls, p in zip(classes, proba)}
    for cls in config.CLASSES:
        probs.setdefault(cls, 0.0)
    evidence = _url_evidence(text)
    probs = _boost_for_url_evidence(probs, evidence)
    if write_log:
        log_event("prediction", run_id=run_id, mode=mode, probabilities=probs,
                  url_signals=[item["name"] for item in evidence])

    verdict, confidence = _verdict_from_probs(probs)
    keywords = find_keywords(text)
    if write_log:
        log_event("keywords_extracted", run_id=run_id, count=len(keywords))

    return {
        "label": max(probs, key=probs.get),
        "verdict": verdict,
        "confidence": round(float(confidence), 4),
        "probabilities": probs,
        "keywords": keywords,
        "signals": evidence,
        "cleaned": cleaned,
        "run_id": run_id,
        "mode": mode,
    }
