"""Iris theme - violet-blue palette, soft rounded surfaces, dense visual detail.

The CSS here is presentation only: no page logic lives in this module, and every
helper returns a plain HTML string so pages can compose their own layout.
"""
from __future__ import annotations

import html

import streamlit as st

VERDICT_HEX = {
    "PHISHING": "#ff4d6d",
    "SUSPICIOUS": "#ffc247",
    "SPAM": "#ff9a5c",
    "SAFE": "#35e59b",
}

VERDICT_HINT = {
    "PHISHING": "Treat it as hostile. Do not click, do not reply, do not pay.",
    "SUSPICIOUS": "Borderline. Verify the sender through a channel you already trust.",
    "SPAM": "Bulk marketing. Safe to ignore, but nothing valuable is in it.",
    "SAFE": "No phishing pattern found. Still check the sender if money is involved.",
}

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
.stApp {
  background:
    radial-gradient(circle at 12% -8%, #2a1e60 0%, transparent 42%),
    radial-gradient(circle at 88% -4%, #1d1550 0%, transparent 38%),
    radial-gradient(circle at 50% 108%, #1a1440 0%, transparent 45%),
    var(--bg);
  color: var(--text);
}
.block-container { padding-top: 2.2rem; padding-bottom: 3rem; max-width: 1180px; }
section[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #1b1640 0%, #120e28 100%);
  border-right: 1px solid var(--line);
}
section[data-testid="stSidebar"] * { color: var(--text); }
h1, h2, h3, h4 { color: var(--text); letter-spacing: .2px; }
h2 { font-size: 1.45rem; margin-bottom: .2rem; }
h3 { font-size: 1.1rem; margin-top: .4rem; }
p, li, span, label, div { color: var(--text); }
a { color: var(--iris-soft); }
hr { border-color: var(--line); }

/* ---------- hero ---------- */
.phish-hero {
  position: relative; overflow: hidden; border-radius: 26px; padding: 26px 30px 24px 30px;
  margin-bottom: 22px; border: 1px solid rgba(139,123,255,.35);
  background:
    radial-gradient(circle at 88% 12%, rgba(139,123,255,.30) 0%, transparent 55%),
    linear-gradient(135deg, #221a4d 0%, #171231 60%, #120e26 100%);
  box-shadow: 0 18px 44px rgba(6,4,18,.55);
}
.phish-hero:after {
  content: ""; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(90deg, rgba(139,123,255,.10), transparent 40%);
}
.phish-hero .kicker {
  font-size: .72rem; letter-spacing: .22em; text-transform: uppercase; color: var(--iris-soft);
  font-weight: 700; margin-bottom: 10px;
}
.phish-hero h1 {
  font-size: 2.05rem; line-height: 1.15; margin: 0 0 8px 0; color: #fff;
  text-shadow: 0 0 26px rgba(139,123,255,.45);
}
.phish-hero p { margin: 0; color: var(--muted); font-size: .95rem; max-width: 62ch; }
.hero-badges { margin-top: 16px; display: flex; flex-wrap: wrap; gap: 8px; }
.hero-badge {
  font-size: .74rem; font-weight: 700; letter-spacing: .04em; padding: 6px 12px;
  border-radius: 999px; color: #ded8ff; background: rgba(139,123,255,.16);
  border: 1px solid rgba(139,123,255,.38);
}

/* ---------- section headings ---------- */
.phish-section {
  display: flex; align-items: center; gap: 10px; margin: 26px 0 12px 0;
  font-size: .74rem; letter-spacing: .18em; text-transform: uppercase;
  color: var(--muted); font-weight: 700;
}
.phish-section:before {
  content: ""; width: 4px; height: 16px; border-radius: 4px;
  background: linear-gradient(180deg, var(--iris-soft), var(--iris));
}

/* ---------- verdict banner ---------- */
.phish-banner {
  border-radius: 24px; padding: 20px 24px; margin: 6px 0 16px 0;
  font-weight: 800; font-size: 1.55rem; letter-spacing: .5px;
  box-shadow: 0 12px 34px rgba(0,0,0,.4);
}
.phish-banner small {
  display: block; font-weight: 500; font-size: .85rem; opacity: .9; margin-top: 8px;
  letter-spacing: 0;
}
.verdict-PHISHING { background: rgba(255,77,109,.14); color: #ff9aab; border: 1px solid rgba(255,77,109,.45); border-left: 8px solid var(--red); }
.verdict-SUSPICIOUS { background: rgba(255,194,71,.12); color: #ffd68a; border: 1px solid rgba(255,194,71,.40); border-left: 8px solid var(--amber); }
.verdict-SPAM { background: rgba(255,154,92,.12); color: #ffbb8a; border: 1px solid rgba(255,154,92,.40); border-left: 8px solid var(--orange); }
.verdict-SAFE { background: rgba(53,229,155,.12); color: #8bf0c4; border: 1px solid rgba(53,229,155,.40); border-left: 8px solid var(--green); }

/* ---------- generic card ---------- */
.phish-card {
  background: linear-gradient(180deg, var(--panel-2), var(--panel));
  border: 1px solid var(--line); border-radius: 20px; padding: 18px 20px; margin-bottom: 14px;
  box-shadow: 0 10px 26px rgba(6,4,18,.35);
}
.phish-card h4 { margin: 0 0 10px 0; font-size: .95rem; color: var(--text); }
.phish-card .hint { color: var(--muted); font-size: .82rem; }

/* ---------- stat grid ---------- */
.stat-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 12px; margin-bottom: 6px; }
.stat {
  background: linear-gradient(180deg, var(--panel-2), var(--panel));
  border: 1px solid var(--line); border-radius: 18px; padding: 14px 16px;
  box-shadow: 0 8px 22px rgba(6,4,18,.30);
}
.stat .label { font-size: .70rem; letter-spacing: .14em; text-transform: uppercase; color: var(--muted); font-weight: 700; }
.stat .value { font-size: 1.6rem; font-weight: 800; margin-top: 6px; color: var(--iris-soft); }
.stat .foot { font-size: .76rem; color: var(--muted); margin-top: 2px; }
.stat.accent { border-color: rgba(139,123,255,.45); }
.stat.red .value { color: #ff9aab; }
.stat.green .value { color: #8bf0c4; }
.stat.amber .value { color: #ffd68a; }

/* ---------- confidence gauge ---------- */
.gauge-wrap { display: flex; flex-direction: column; align-items: center; justify-content: center; }
.gauge-wrap svg { width: 100%; max-width: 230px; height: auto; }
.gauge-val { font-size: 1.9rem; font-weight: 800; margin-top: -34px; letter-spacing: .5px; }
.gauge-lab { font-size: .72rem; letter-spacing: .16em; text-transform: uppercase; color: var(--muted); margin-top: 2px; }
.gauge-verdict { margin-top: 10px; font-weight: 700; font-size: .9rem; }

/* ---------- probability bars ---------- */
.prob { margin-bottom: 10px; }
.prob-head { display: flex; justify-content: space-between; font-size: .82rem; margin-bottom: 4px; }
.prob-head .name { text-transform: capitalize; letter-spacing: .04em; }
.prob-head .val { font-variant-numeric: tabular-nums; color: var(--muted); font-weight: 700; }
.prob-track { height: 10px; border-radius: 999px; background: #100c22; border: 1px solid var(--line); overflow: hidden; }
.prob-fill { height: 100%; border-radius: 999px; }

/* ---------- chips / evidence ---------- */
.chip-row { display: flex; flex-wrap: wrap; gap: 8px; }
.chip {
  display: inline-flex; align-items: center; gap: 6px; font-size: .78rem; font-weight: 700;
  padding: 6px 12px; border-radius: 999px; border: 1px solid rgba(139,123,255,.45);
  background: rgba(139,123,255,.14); color: #e3ddff;
}
.chip .count { font-weight: 800; opacity: .75; font-size: .72rem; }
.chip.red { border-color: rgba(255,77,109,.5); background: rgba(255,77,109,.14); color: #ffb3bf; }
.chip.amber { border-color: rgba(255,194,71,.45); background: rgba(255,194,71,.12); color: #ffdda3; }
.chip.green { border-color: rgba(53,229,155,.45); background: rgba(53,229,155,.12); color: #a6f5d2; }
.chip.muted { border-color: var(--line); background: rgba(255,255,255,.03); color: var(--muted); }

.evidence-item {
  border: 1px solid var(--line); border-radius: 16px; padding: 12px 14px; margin-bottom: 10px;
  background: linear-gradient(180deg, #1d1840, #161230);
}
.evidence-item .name { font-weight: 800; font-size: .86rem; letter-spacing: .03em; }
.evidence-item .detail { color: var(--muted); font-size: .82rem; margin-top: 4px; }
.evidence-item.strong { border-left: 5px solid var(--red); }
.evidence-item.support { border-left: 5px solid var(--amber); }

/* ---------- highlighted input ---------- */
.phish-input {
  background: #120f27; border: 1px solid var(--line); border-radius: 18px;
  padding: 16px 18px; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: .9rem; white-space: pre-wrap; word-break: break-word; line-height: 1.65;
  box-shadow: inset 0 1px 0 rgba(255,255,255,.03);
}
.phish-kw {
  background: rgba(139,123,255,.26); color: #f2eeff; padding: 2px 7px; border-radius: 8px;
  font-weight: 700; box-shadow: inset 0 0 0 1px rgba(139,123,255,.55);
}

/* ---------- advice ---------- */
.advice { border-radius: 20px; padding: 16px 20px; border: 1px solid var(--line);
  background: linear-gradient(180deg, var(--panel-2), var(--panel)); }
.advice ul { margin: 8px 0 0 0; padding-left: 20px; }
.advice li { color: var(--muted); font-size: .86rem; margin-bottom: 6px; }

/* ---------- widgets ---------- */
.stButton>button, .stDownloadButton>button {
  background: linear-gradient(135deg, #8b7bff 0%, #b3a6ff 100%);
  color: #140f2e; border: 0; border-radius: 14px; font-weight: 700; padding: .5rem 1.1rem;
  box-shadow: 0 8px 20px rgba(139,123,255,.28); transition: transform .12s ease, filter .12s ease;
}
.stButton>button, .stButton>button *, .stDownloadButton>button, .stDownloadButton>button * { color: #140f2e !important; }
.stButton>button[kind="secondary"], .stDownloadButton>button[kind="secondary"] {
  background: rgba(139,123,255,.13); border: 1px solid rgba(139,123,255,.45);
  box-shadow: none; }
.stButton>button[kind="secondary"] *, .stDownloadButton>button[kind="secondary"] * { color: #ddd6ff !important; }
.stButton>button[kind="secondary"]:hover { background: rgba(139,123,255,.24); border-color: rgba(179,166,255,.75); }
.stButton>button:hover, .stDownloadButton>button:hover { filter: brightness(1.08); transform: translateY(-1px); color: #140f2e; }
.stButton>button:focus, .stDownloadButton>button:focus { color: #140f2e; box-shadow: 0 0 0 3px rgba(139,123,255,.35); }
div[data-testid="stMetric"] {
  background: linear-gradient(180deg, var(--panel-2), var(--panel));
  border: 1px solid var(--line); border-radius: 18px; padding: 14px 16px;
}
div[data-testid="stMetricValue"] { color: var(--iris-soft); font-size: 1.5rem; }
div[data-testid="stMetricLabel"] { color: var(--muted); }
div[data-testid="stExpander"] { border-radius: 16px; border: 1px solid var(--line); background: var(--panel); }
.stTextArea textarea {
  background: #120f27 !important; border-radius: 18px !important;
  border: 1px solid var(--line) !important; color: var(--text) !important;
  font-size: .92rem !important; line-height: 1.6 !important;
}
div[role="radiogroup"] { gap: 8px; }
div[role="radiogroup"] label {
  background: rgba(139,123,255,.10); border: 1px solid var(--line);
  border-radius: 999px; padding: 4px 14px;
}
div[role="radiogroup"] label:hover { border-color: rgba(139,123,255,.55); }
div[data-baseweb="select"] > div { background: #171234 !important; border-color: var(--line) !important; border-radius: 12px !important; }
div[data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 18px; overflow: hidden; }
.stTabs [data-baseweb="tab-list"] { gap: 6px; }
.stTabs [data-baseweb="tab"] { border-radius: 999px; padding: 6px 16px; background: rgba(139,123,255,.08); }
.stTabs [aria-selected="true"] { background: rgba(139,123,255,.22) !important; color: #fff !important; }
.phish-foot { margin-top: 34px; padding-top: 14px; border-top: 1px solid var(--line);
  color: var(--muted); font-size: .76rem; display: flex; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
</style>
"""


def inject() -> None:
    """Apply the iris theme once per page render."""
    st.markdown(CSS, unsafe_allow_html=True)


def hero(kicker: str, title: str, subtitle: str, badges: list[str] | None = None) -> None:
    """Page header card."""
    chips = "".join(f'<span class="hero-badge">{html.escape(b)}</span>' for b in badges or [])
    st.markdown(
        f'<div class="phish-hero"><div class="kicker">{html.escape(kicker)}</div>'
        f"<h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p>"
        f'<div class="hero-badges">{chips}</div></div>',
        unsafe_allow_html=True,
    )


def section(label: str) -> None:
    """Small uppercase section divider."""
    st.markdown(f'<div class="phish-section">{html.escape(label)}</div>', unsafe_allow_html=True)


def verdict_banner(verdict: str, confidence: float, mode: str) -> str:
    """Return the HTML for the colour-coded verdict banner."""
    return (f'<div class="phish-banner verdict-{verdict}">{verdict}'
            f'<small>{confidence * 100:.1f}% confidence &middot; {mode} mode &middot; '
            f'{html.escape(VERDICT_HINT.get(verdict, ""))}</small></div>')


def gauge(confidence: float, verdict: str) -> str:
    """Semicircular confidence gauge (pure SVG, no extra dependency)."""
    pct = max(0.0, min(1.0, float(confidence)))
    colour = VERDICT_HEX.get(verdict, "#8b7bff")
    arc = 251.33  # pi * 80, the length of the half circle below
    dash = arc * pct
    return (
        '<div class="gauge-wrap"><svg viewBox="0 0 200 124" role="img" '
        f'aria-label="confidence {pct * 100:.1f} percent">'
        '<path d="M20,110 A80,80 0 0 1 180,110" fill="none" stroke="#241d4d" '
        'stroke-width="14" stroke-linecap="round"/>'
        '<path d="M20,110 A80,80 0 0 1 180,110" fill="none" '
        f'stroke="{colour}" stroke-width="14" stroke-linecap="round" '
        f'stroke-dasharray="{dash:.1f} {arc:.1f}"/>'
        '<text x="20" y="122" fill="#b3a9d9" font-size="9" text-anchor="middle">0</text>'
        '<text x="180" y="122" fill="#b3a9d9" font-size="9" text-anchor="middle">100</text>'
        "</svg>"
        f'<div class="gauge-val" style="color:{colour}">{pct * 100:.1f}%</div>'
        '<div class="gauge-lab">confidence</div>'
        f'<div class="gauge-verdict" style="color:{colour}">{html.escape(verdict)}</div></div>'
    )


def prob_bars(probabilities: dict[str, float]) -> str:
    """One labelled bar per class probability."""
    colour = {"phishing": "#ff4d6d", "spam": "#ff9a5c", "safe": "#35e59b"}
    parts = []
    for label, value in sorted(probabilities.items(), key=lambda kv: -float(kv[1])):
        pct = max(0.0, min(1.0, float(value))) * 100
        parts.append(
            f'<div class="prob"><div class="prob-head"><span class="name">{html.escape(label)}</span>'
            f'<span class="val">{pct:.1f}%</span></div>'
            f'<div class="prob-track"><div class="prob-fill" '
            f'style="width:{pct:.2f}%;background:{colour.get(label, "#8b7bff")}"></div></div></div>'
        )
    return "".join(parts)


def stat_cards(cards: list[tuple[str, str, str, str]]) -> None:
    """Grid of stat cards: (label, value, foot, tone)."""
    blocks = []
    for label, value, foot, tone in cards:
        cls = "stat" + (f" {tone}" if tone else "")
        blocks.append(
            f'<div class="{cls}"><div class="label">{html.escape(label)}</div>'
            f'<div class="value">{html.escape(str(value))}</div>'
            f'<div class="foot">{html.escape(foot)}</div></div>'
        )
    st.markdown(f'<div class="stat-grid">{"".join(blocks)}</div>', unsafe_allow_html=True)


def footer(note: str) -> None:
    st.markdown(
        f'<div class="phish-foot"><span>{html.escape(note)}</span>'
        "<span>PhishGuard &middot; Sprints AI &amp; ML Boot Camp</span></div>",
        unsafe_allow_html=True,
    )
