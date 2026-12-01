"""Canonical text cleaning and tokenisation (FR-C1 - FR-C6).

``clean_text`` is the single entry point used by both training and inference, so
the two paths can never drift apart. Tokenisation is regex based on purpose: it
needs no downloaded model assets, so a fresh clone can train and predict offline
after ``pip install`` (see README, "Stack choices").
"""
from __future__ import annotations

import re
import unicodedata

URL_RE = re.compile(r"(?i)\b(?:https?://|www\.)\S+")
EMAIL_RE = re.compile(r"(?i)\b[\w.+-]+@[\w-]+\.[\w.-]+")
NUM_RE = re.compile(r"\b\d+(?:[.,]\d+)*\b")
HTML_TAG_RE = re.compile(r"<[^>]{1,200}>")
NON_PRINTABLE_RE = re.compile(r"[^\x20-\x7E\u00A0-\uFFFF]")
WS_RE = re.compile(r"\s+")
TOKEN_RE = re.compile(r"[a-z0-9]+|<url>|<email>|<num>")

STOPWORDS = frozenset("""
a about above after again against all am an and any are as at be because been
before being below between both but by can cannot could did do does doing down
during each few for from further had has have having he her here hers herself him
himself his how i if in into is it its itself just me more most my myself no nor
not now of off on once only or other our ours out over own same she should so some
such than that the their theirs them then there these they this those through to
too under until up very was we were what when where which while who whom why will
with would you your yours yourself yourselves
""".split())


def strip_html(text: str) -> str:
    """Remove HTML tags before they can pollute the vocabulary (FR-C2)."""
    return HTML_TAG_RE.sub(" ", text)


def clean_text(text: str) -> str:
    """Lowercase, strip HTML, mask URLs / emails / numbers, collapse whitespace.

    URLs are replaced with ``<url>`` rather than deleted: a link inside an email
    is one of the strongest phishing signals we have.
    """
    if text is None:
        return ""
    if not isinstance(text, str):
        text = str(text)
    text = unicodedata.normalize("NFKC", text)
    text = strip_html(text)
    text = text.lower()
    text = URL_RE.sub(" <url> ", text)
    text = EMAIL_RE.sub(" <email> ", text)
    text = NUM_RE.sub(" <num> ", text)
    text = NON_PRINTABLE_RE.sub(" ", text)
    return WS_RE.sub(" ", text).strip()


def tokenize(text: str) -> list[str]:
    """Split cleaned text into tokens, keeping the placeholder tokens."""
    return TOKEN_RE.findall(clean_text(text))


def preprocess(text: str) -> str:
    """Full pipeline used by the vectoriser: clean -> tokenise -> drop stopwords."""
    tokens = []
    for tok in tokenize(text):
        if tok in ("<url>", "<email>", "<num>"):
            tokens.append(tok)
        elif len(tok) > 1 and tok not in STOPWORDS:
            tokens.append(tok)
    return " ".join(tokens)


if __name__ == "__main__":
    # FR-C6: five inline checks, runnable with `python utils/preprocess.py`.
    assert clean_text("HELLO   World") == "hello world"
    assert "<url>" in clean_text("click http://a.example/x?y=1 now")
    assert "<email>" in clean_text("mail me at a.b@c.io")
    assert clean_text("<b>Pay</b> now") == "pay now"
    assert "the" not in preprocess("the account").split()
    print("All preprocessing tests passed.")
