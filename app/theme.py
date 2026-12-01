"""Dark cybersecurity theme (FR-G7) - a CSS injection helper."""
from __future__ import annotations

import streamlit as st

CSS = """
<style>
:root {
  --bg: #070b0f;
  --panel: #0f1720;
  --panel-2: #131c26;
  --text: #e6f1ea;
  --muted: #8ea3b0;
  --green: #22e07a;
  --red: #ff3b3b;
  --amber: #ffb020;
  --orange: #ff8c42;
  --line: #1e2a36;
}
.stApp { background: radial-gradient(circle at 20% 0%, #0d1a24 0%, var(--bg) 55%); color: var(--text); }
section[data-testid="stSidebar"] { background: var(--panel); border-right: 1px solid var(--line); }
h1, h2, h3, h4 { color: var(--text); letter-spacing: .2px; }
p, li, span, label, div { color: var(--text); }
.phish-banner { border-radius: 14px; padding: 18px 22px; margin: 6px 0 14px 0;
  font-weight: 700; font-size: 1.35rem; border: 1px solid rgba(255,255,255,.08); }
.phish-banner small { display: block; font-weight: 500; font-size: .85rem; opacity: .85; margin-top: 4px; }
.verdict-PHISHING { background: rgba(255,59,59,.12); color: var(--red); border-left: 6px solid var(--red); }
.verdict-SUSPICIOUS { background: rgba(255,176,32,.12); color: var(--amber); border-left: 6px solid var(--amber); }
.verdict-SPAM { background: rgba(255,140,66,.12); color: var(--orange); border-left: 6px solid var(--orange); }
.verdict-SAFE { background: rgba(34,224,122,.12); color: var(--green); border-left: 6px solid var(--green); }
.phish-card { background: var(--panel-2); border: 1px solid var(--line); border-radius: 12px;
  padding: 16px 18px; margin-bottom: 12px; }
.phish-kw { background: rgba(255,59,59,.18); color: #ffd9d9; padding: 1px 5px; border-radius: 5px;
  font-weight: 600; }
.phish-input { background: #0b1219; border: 1px solid var(--line); border-radius: 10px;
  padding: 14px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: .92rem;
  white-space: pre-wrap; word-break: break-word; line-height: 1.55; }
.stButton>button { background: #12303f; color: var(--green); border: 1px solid #1d4c63; border-radius: 10px; }
.stButton>button:hover { border-color: var(--green); color: #eafff3; }
div[data-testid="stMetricValue"] { color: var(--green); }
</style>
"""


def inject() -> None:
    """Apply the dark theme once per page render."""
    st.markdown(CSS, unsafe_allow_html=True)


def verdict_banner(verdict: str, confidence: float, mode: str) -> str:
    """Return the HTML for the colour-coded verdict banner."""
    labels = {"PHISHING": "PHISHING", "SUSPICIOUS": "SUSPICIOUS",
              "SPAM": "SPAM", "SAFE": "SAFE"}
    return (f'<div class="phish-banner verdict-{verdict}">{labels.get(verdict, verdict)}'
            f'<small>{confidence * 100:.1f}% confidence &middot; {mode} mode</small></div>')
