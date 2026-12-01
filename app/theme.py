"""Iris theme (CSS injection helper) - violet-blue iris, rounded, readable."""
from __future__ import annotations

import streamlit as st

CSS = """
<style>
:root {
  --bg: #0c0a1a;
  --panel: #161230;
  --panel-2: #1f1a3d;
  --text: #ece9ff;
  --muted: #b3a9d9;
  --iris: #8b7bff;
  --iris-soft: #b3a6ff;
  --green: #35e59b;
  --red: #ff4d6d;
  --amber: #ffc247;
  --orange: #ff9a5c;
  --line: #2e2755;
}
.stApp { background:
  radial-gradient(circle at 15% -10%, #241a52 0%, transparent 45%),
  radial-gradient(circle at 85% 0%, #1a1440 0%, transparent 40%),
  var(--bg); color: var(--text); }
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #1b1640 0%, #120e28 100%);
  border-right: 1px solid var(--line); }
h1, h2, h3, h4 { color: var(--text); letter-spacing: .2px; }
h1 { text-shadow: 0 0 18px rgba(139,123,255),.35); }
p, li, span, label, div { color: var(--text); }
.phish-banner { border-radius: 22px; padding: 20px 24px; margin: 8px 0 16px 0;
  font-weight: 700; font-size: 1.4rem; letter-spacing: .4px;
  box-shadow: 0 10px 30px rgba(0,0,0,.35); backdrop-filter: blur(4px); }
.phish-banner small { display: block; font-weight: 500; font-size: .85rem; opacity: .85; margin-top: 6px; }
.verdict-PHISHING { background: rgba(255,77,109,.14); color: #ff8fa3; border: 1px solid rgba(255,77,109,.45); border-left: 8px solid var(--red); }
.verdict-SUSPICIOUS { background: rgba(255,194,71,.12); color: #ffd68a; border: 1px solid rgba(255,194,71,.4); border-left: 8px solid var(--amber); }
.verdict-SPAM { background: rgba(255,154,92,.12); color: #ffbb8a; border: 1px solid rgba(255,154,92,.4); border-left: 8px solid var(--orange); }
.verdict-SAFE { background: rgba(53,229,155,.12); color: #8bf0c4; border: 1px solid rgba(53,229,155,.4); border-left: 8px solid var(--green); }
.phish-card { background: linear-gradient(180deg, var(--panel-2), var(--panel));
  border: 1px solid var(--line); border-radius: 18px; padding: 18px 20px; margin-bottom: 14px; }
.phish-kw { background: rgba(139,123,255),.25); color: #e7e2ff; padding: 2px 7px; border-radius: 8px;
  font-weight: 700; box-shadow: inset 0 0 0 1px rgba(139,123,255),.5); }
.phish-input { background: #14102b; border: 1px solid var(--line); border-radius: 16px;
  padding: 16px 18px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: .92rem;
  white-space: pre-wrap; word-break: break-word; line-height: 1.6; }
.stButton>button, .stDownloadButton>button {
  background: linear-gradient(135deg, #8b7bff 0%, #b3a6ff 100%);
  color: #140f2e; border: 0; border-radius: 14px; font-weight: 700; padding: .5rem 1.1rem;
  box-shadow: 0 6px 18px rgba(139,123,255),.28); }
.stButton>button:hover, .stDownloadButton>button:hover { filter: brightness(1.07); color: #140f2e; }
div[data-testid="stMetric"] { background: linear-gradient(180deg, var(--panel-2), var(--panel));
  border: 1px solid var(--line); border-radius: 18px; padding: 14px 16px; }
div[data-testid="stMetricValue"] { color: var(--iris); }
div[data-testid="stExpander"] { border-radius: 16px; border: 1px solid var(--line); background: var(--panel); }
.stTextArea textarea { background: #14102b !important; border-radius: 16px !important;
  border: 1px solid var(--line) !important; color: var(--text) !important; }
div[role="radiogroup"] label { background: rgba(139,123,255),.10); border: 1px solid var(--line);
  border-radius: 999px; padding: 4px 12px; }
</style>
"""


def inject() -> None:
    """Apply the iris theme once per page render."""
    st.markdown(CSS, unsafe_allow_html=True)


def verdict_banner(verdict: str, confidence: float, mode: str) -> str:
    """Return the HTML for the colour-coded verdict banner."""
    return (f'<div class="phish-banner verdict-{verdict}">{verdict}'
            f'<small>{confidence * 100:.1f}% confidence &middot; {mode} mode</small></div>')
