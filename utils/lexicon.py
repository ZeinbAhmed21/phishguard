"""Curated phishing / spam phrase list and the keyword extractor (FR-F5).

Choice: option (a) of FR-F5 - a curated lexicon - rather than the model's top
coefficients. Reason: the UI has to highlight the exact words a human can see in
the text, and a lexicon gives a stable, explainable set that never drifts between
retrains. The model still decides the verdict; the lexicon only explains it.
"""
from __future__ import annotations

import re

PHISHING_PHRASES = [
    # urgency and pressure
    "urgent", "immediately", "within 24 hours", "within 48 hours",
    "within 72 hours", "24 hours", "48 hours", "72 hours", "final notice",
    "last warning", "act now", "expires today", "failure to act",
    "permanent closure", "account closure", "time sensitive",
    # account and credential theft
    "verify", "verify your identity", "verify your account", "confirm your identity",
    "secure your account", "unusual sign-in", "unusual activity", "suspicious activity",
    "unauthorized access", "account suspended", "suspended", "suspension",
    "temporarily suspended", "locked", "restricted", "reactivate",
    "update your payment", "update your details", "password", "credentials",
    "login", "sign in", "click here", "click the link", "click below", "click",
    # money and data extraction
    "bank account", "bank details", "credit card", "card details", "social security",
    "wire transfer", "payment", "pay", "redelivery fee", "delivery fee",
    "processing fee", "gift card", "bitcoin", "crypto wallet",
    "claim", "claim your prize", "congratulations", "you have won", "won",
    "lottery", "prize", "funds", "beneficiary", "inheritance",
    # delivery / invoice lures
    "could not be delivered", "undelivered", "parcel", "shipment on hold",
    "invoice attached", "overdue invoice", "final reminder",
    # impersonation cues
    "dear customer", "dear user", "dear valued customer", "official notice",
    "security team", "support team", "helpdesk",
]

SPAM_PHRASES = [
    "win", "winner", "free", "reply yes", "limited", "limited time",
    "today only", "get rich quick", "secret", "guaranteed", "no risk",
    "work from home", "make money", "cash", "discount", "offer",
    "buy now", "order now", "exclusive deal", "money back", "unsubscribe",
    "promo", "coupon", "cheap", "best price", "earn extra",
]

# Number-based time pressure such as "within 24 hours" is covered above, but a
# free-form "36 hours" should still be surfaced.
TIME_PRESSURE_RE = re.compile(r"\b\d{1,2}\s*(?:hours?|hrs?)\b", re.IGNORECASE)

ALL_PHRASES = PHISHING_PHRASES + SPAM_PHRASES

_SUFFIXES = ("ingly", "edly", "ing", "ed", "es", "s", "ly")


def _stem(word: str) -> str:
    """Tiny suffix stripper so 'clicking' matches 'click' and 'claims' matches 'claim'."""
    for suf in _SUFFIXES:
        if word.endswith(suf) and len(word) - len(suf) >= 3:
            return word[: -len(suf)]
    return word


def _phrase_pattern(phrase: str) -> re.Pattern:
    """Build a regex where spaces and hyphens are interchangeable."""
    parts = [re.escape(p) for p in re.split(r"[\s\-]+", phrase) if p]
    body = r"[\s\-]+".join(parts)
    if " " not in phrase and "-" not in phrase:
        # single word: tolerate plural / past / continuous forms
        return re.compile(rf"\b{body}(?:ingly|edly|ing|ed|es|s|ly)?\b", re.IGNORECASE)
    return re.compile(rf"\b{body}\b", re.IGNORECASE)


_PATTERNS = [(p, _phrase_pattern(p)) for p in ALL_PHRASES]


def find_keywords(text: str) -> list[str]:
    """Return the lexicon phrases present in ``text``, in order of appearance."""
    if not text:
        return []
    text = re.sub(r"\s+", " ", str(text))
    hits: list[tuple[int, int, str]] = []

    for phrase, pattern in _PATTERNS:
        match = pattern.search(text)
        if match:
            hits.append((match.start(), match.end(), phrase))

    for match in TIME_PRESSURE_RE.finditer(text):
        hits.append((match.start(), match.end(), match.group(0).lower()))

    hits.sort(key=lambda h: (h[0], -(h[1] - h[0])))

    kept: list[tuple[int, int, str]] = []
    for start, end, phrase in hits:
        # Drop a single word that is already covered by a longer matched phrase,
        # e.g. keep "click here" and drop the bare "click" inside it.
        if any(s <= start and end <= e and (e - s) > (end - start) for s, e, _ in kept):
            continue
        if any(p == phrase for _, _, p in kept):
            continue
        kept.append((start, end, phrase))

    return [phrase for _, _, phrase in kept]


def lexicon_weights() -> dict[str, float]:
    """Optional weights for the UI (phishing phrases count double)."""
    weights = {p: 2.0 for p in PHISHING_PHRASES}
    weights.update({p: 1.0 for p in SPAM_PHRASES})
    return weights


if __name__ == "__main__":
    demo = "URGENT: your account will be suspended in 24 hours. Click here to verify."
    print(find_keywords(demo))
