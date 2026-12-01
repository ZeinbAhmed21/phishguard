"""Dashboard page (FR-G4): totals, phishing rate and two charts."""
from __future__ import annotations

from collections import Counter

import pandas as pd
import streamlit as st

from utils.storage import read_history


def render() -> None:
    st.header("Dashboard")
    rows = read_history(limit=None)
    if not rows:
        st.info("No scans yet. Run one on the Scanner page and the numbers appear here.")
        return

    frame = pd.DataFrame(rows)
    frame["confidence"] = pd.to_numeric(frame["confidence"], errors="coerce").fillna(0.0)
    total = len(frame)
    phishing_pct = (frame["verdict"] == "PHISHING").mean() * 100
    safe_pct = (frame["verdict"] == "SAFE").mean() * 100
    avg_conf = frame["confidence"].mean() * 100

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total scans", f"{total}")
    c2.metric("Phishing %", f"{phishing_pct:.0f}%")
    c3.metric("Safe %", f"{safe_pct:.0f}%")
    c4.metric("Avg confidence", f"{avg_conf:.0f}%")

    left, right = st.columns(2)
    with left:
        st.subheader("Verdict distribution")
        counts = frame["verdict"].value_counts()
        st.bar_chart(counts)
    with right:
        st.subheader("Scans per day")
        days = pd.to_datetime(frame["timestamp"], errors="coerce").dt.date
        st.line_chart(days.value_counts().sort_index())

    st.subheader("Top keywords")
    tokens: Counter[str] = Counter()
    for value in frame["keywords"].fillna(""):
        tokens.update(t for t in str(value).split(";") if t)
    if tokens:
        st.bar_chart(pd.Series(dict(tokens.most_common(10))))
    else:
        st.caption("No keywords captured yet.")
