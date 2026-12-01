"""Dashboard page (FR-G4): totals, phishing rate and charts."""
from __future__ import annotations

from collections import Counter

import matplotlib
import pandas as pd
import streamlit as st

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from utils.storage import read_history  # noqa: E402

IRIS = "#8b7bff"
PALETTE = {"PHISHING": "#ff4d6d", "SUSPICIOUS": "#ffc247", "SPAM": "#ff9a5c", "SAFE": "#35e59b"}


def _figure(fig) -> None:
    """Render a matplotlib figure on the dark iris background."""
    fig.patch.set_facecolor("#161230")
    for ax in fig.axes:
        ax.set_facecolor("#161230")
        ax.tick_params(colors="#b3a9d9", labelsize=8)
        for spine in ax.spines.values():
            spine.set_color("#2e2755")
        ax.title.set_color("#ece9ff")
        ax.xaxis.label.set_color("#b3a9d9")
        ax.yaxis.label.set_color("#b3a9d9")
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)


def render() -> None:
    st.header("Dashboard")
    rows = read_history(limit=None)
    if not rows:
        st.info("No scans yet. Run one on the Scanner page and the numbers appear here.")
        return

    frame = pd.DataFrame(rows)
    frame["confidence"] = pd.to_numeric(frame["confidence"], errors="coerce").fillna(0.0)
    total = len(frame)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total scans", f"{total}")
    c2.metric("Phishing %", f"{(frame['verdict'] == 'PHISHING').mean() * 100:.0f}%")
    c3.metric("Safe %", f"{(frame['verdict'] == 'SAFE').mean() * 100:.0f}%")
    c4.metric("Avg confidence", f"{frame['confidence'].mean() * 100:.0f}%")

    left, right = st.columns(2)
    with left:
        st.subheader("Verdict distribution")
        counts = frame["verdict"].value_counts()
        fig, ax = plt.subplots(figsize=(5, 3.2), dpi=130)
        ax.bar(counts.index, counts.values,
               color=[PALETTE.get(v, IRIS) for v in counts.index], width=.55)
        ax.set_ylabel("scans")
        for i, value in enumerate(counts.values):
            ax.text(i, value, str(value), ha="center", va="bottom", color="#ece9ff", fontsize=9)
        fig.tight_layout()
        _figure(fig)
    with right:
        st.subheader("Scans per day")
        days = pd.to_datetime(frame["timestamp"], errors="coerce").dt.date
        per_day = days.value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(5, 3.2), dpi=130)
        ax.plot([str(d) for d in per_day.index], per_day.values, marker="o", color=IRIS, linewidth=2)
        ax.fill_between(range(len(per_day)), per_day.values, color=IRIS, alpha=.18)
        ax.set_ylabel("scans")
        fig.tight_layout()
        _figure(fig)

    st.subheader("Top keywords")
    tokens: Counter[str] = Counter()
    for value in frame["keywords"].fillna(""):
        tokens.update(t for t in str(value).split(";") if t)
    if tokens:
        top = dict(tokens.most_common(10))
        fig, ax = plt.subplots(figsize=(9, 3.2), dpi=130)
        ax.barh(list(top)[::-1], list(top.values())[::-1], color=IRIS, height=.6)
        ax.set_xlabel("occurrences")
        fig.tight_layout()
        _figure(fig)
    else:
        st.caption("No keywords captured yet.")
