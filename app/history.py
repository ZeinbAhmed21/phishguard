"""History page (FR-G5): filterable scan log, CSV export, confirmed clear."""
from __future__ import annotations

import pandas as pd
import streamlit as st

import config
from app.theme import hero, section, stat_cards
from utils.storage import clear_history, read_history

VERDICT_ORDER = ["PHISHING", "SUSPICIOUS", "SPAM", "SAFE"]
MODE_LABEL = {"email": "Email", "sms": "SMS", "url": "URL"}


def _frame(rows: list[dict]) -> pd.DataFrame:
    frame = pd.DataFrame(rows)
    frame["confidence"] = pd.to_numeric(frame["confidence"], errors="coerce").fillna(0.0)
    frame["confidence_pct"] = (frame["confidence"] * 100).round(1)
    frame["timestamp"] = pd.to_datetime(frame["timestamp"], errors="coerce", utc=True)
    frame["timestamp"] = frame["timestamp"].dt.tz_convert("Africa/Cairo").dt.strftime(
        "%m-%d %H:%M")
    frame["verdict"] = pd.Categorical(frame["verdict"], categories=VERDICT_ORDER, ordered=True)
    frame["mode"] = frame["mode"].map(lambda m: MODE_LABEL.get(m, str(m).title()))
    frame["keywords"] = frame["keywords"].fillna("").str.replace(";", ", ", regex=False)
    return frame


def render() -> None:
    hero("History",
         "Every scan, one run_id at a time",
         "The log stores a 100-character snippet, never the full message. Export it as CSV "
         "or clear it at any time.",
         ["newest first", "CSV export", "snippet only", "no message bodies"])

    rows = read_history(limit=config.HISTORY_MAX_ROWS)
    if not rows:
        st.info("No scans yet. Run one on the Scanner page and it shows up here.")
        return

    frame = _frame(rows)
    total = len(frame)
    phishing = int((frame["verdict"] == "PHISHING").sum())
    avg_conf = frame["confidence"].mean() * 100
    latest = frame["timestamp"].iloc[0] if total else "-"
    stat_cards([
        ("scans stored", f"{total}", f"cap {config.HISTORY_MAX_ROWS}", "accent"),
        ("phishing", f"{phishing}", f"{phishing / total * 100:.0f}% of scans", "red"),
        ("avg confidence", f"{avg_conf:.0f}%", "mean of stored verdicts", ""),
        ("latest scan", f"{latest}", "Africa/Cairo", ""),
    ])

    section("Filters")
    col1, col2, col3 = st.columns([1.1, 1, 1.6])
    with col1:
        verdicts = st.multiselect("Verdict", VERDICT_ORDER, default=[],
                                  placeholder="all verdicts")
    with col2:
        modes = st.multiselect("Mode", list(MODE_LABEL.values()), default=[],
                               placeholder="all modes")
    with col3:
        needle = st.text_input("Search snippets and keywords", placeholder="e.g. paypal")

    view = frame.copy()
    if verdicts:
        view = view[view["verdict"].isin(verdicts)]
    if modes:
        view = view[view["mode"].isin(modes)]
    if needle.strip():
        needle_lower = needle.strip().lower()
        mask = (view["snippet"].str.lower().str.contains(needle_lower, na=False)
                | view["keywords"].str.lower().str.contains(needle_lower, na=False))
        view = view[mask]

    section(f"Log · {len(view)} of {total} rows")
    if view.empty:
        st.warning("No rows match those filters.")
    else:
        st.dataframe(
            view[["timestamp", "verdict", "confidence_pct", "snippet", "keywords"]],
            width="stretch", hide_index=True, height=470,
            column_config={
                "timestamp": st.column_config.TextColumn("time (EET)", width=110),
                "verdict": st.column_config.TextColumn("verdict", width=110),
                "confidence_pct": st.column_config.ProgressColumn(
                    "conf.", min_value=0, max_value=100, format="%d%%", width=95),
                "snippet": st.column_config.TextColumn("snippet (100 chars)", width=430),
                "keywords": st.column_config.TextColumn("evidence", width=300),
            },
        )

    section("Export and maintenance")
    col1, col2 = st.columns([1, 1])
    with col1:
        st.download_button("Download CSV", data=frame.to_csv(index=False).encode("utf-8"),
                           file_name="phishguard_history.csv", mime="text/csv",
                           use_container_width=True)
        st.caption(f"Exports all {total} rows, not just the filtered view.")
    with col2:
        confirm = st.checkbox("I want to delete the whole history")
        if st.button("Clear history", disabled=not confirm, use_container_width=True):
            clear_history()
            st.success("History cleared.")
            st.rerun()
