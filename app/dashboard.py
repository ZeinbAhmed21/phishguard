"""Dashboard page (FR-G4): totals, verdict mix, model quality and recent risk."""
from __future__ import annotations

import json
from collections import Counter

import matplotlib
import pandas as pd
import streamlit as st

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import config  # noqa: E402
from app.theme import hero, section, stat_cards  # noqa: E402
from utils.storage import read_history  # noqa: E402

IRIS = "#8b7bff"
IRIS_SOFT = "#b3a6ff"
PALETTE = {"PHISHING": "#ff4d6d", "SUSPICIOUS": "#ffc247", "SPAM": "#ff9a5c", "SAFE": "#35e59b"}
BG = "#161230"
MUTED = "#b3a9d9"
TEXT = "#ece9ff"
LINE = "#2e2755"
VERDICT_ORDER = ["PHISHING", "SUSPICIOUS", "SPAM", "SAFE"]


def _figure(fig) -> None:
    """Render a matplotlib figure on the dark iris background."""
    fig.patch.set_facecolor(BG)
    for ax in fig.axes:
        ax.set_facecolor(BG)
        ax.tick_params(colors=MUTED, labelsize=8)
        for spine in ax.spines.values():
            spine.set_color(LINE)
        ax.title.set_color(TEXT)
        ax.xaxis.label.set_color(MUTED)
        ax.yaxis.label.set_color(MUTED)
        ax.grid(color=LINE, alpha=.45, linewidth=.6)
        ax.set_axisbelow(True)
    st.pyplot(fig, use_container_width=True)
    plt.close(fig)


def _metrics() -> dict:
    if not config.METRICS_PATH.exists():
        return {}
    return json.loads(config.METRICS_PATH.read_text(encoding="utf-8"))


def _history_charts(frame: pd.DataFrame) -> None:
    left, right = st.columns(2)
    with left:
        st.subheader("Verdict mix")
        counts = frame["verdict"].value_counts().reindex(VERDICT_ORDER).dropna()
        fig, ax = plt.subplots(figsize=(4.6, 3.4), dpi=130)
        wedges, _ = ax.pie(counts.values, colors=[PALETTE[v] for v in counts.index],
                           startangle=90, counterclock=False,
                           wedgeprops={"width": .42, "edgecolor": BG, "linewidth": 2})
        ax.text(0, .06, f"{int(counts.sum())}", ha="center", va="center", color=TEXT,
                fontsize=18, fontweight="bold")
        ax.text(0, -.14, "scans", ha="center", va="center", color=MUTED, fontsize=8)
        ax.legend(wedges, [f"{v} · {int(c)}" for v, c in zip(counts.index, counts.values)],
                  loc="center left", bbox_to_anchor=(.95, .5), frameon=False,
                  labelcolor=TEXT, fontsize=8)
        ax.set_title("share of verdicts", color=TEXT, fontsize=9)
        fig.tight_layout()
        _figure(fig)
    with right:
        st.subheader("Confidence spread")
        fig, ax = plt.subplots(figsize=(4.6, 3.4), dpi=130)
        bins = [i / 10 for i in range(0, 11)]
        ax.hist(frame["confidence"].clip(0, 1), bins=bins, color=IRIS, alpha=.85,
                edgecolor=BG, linewidth=1)
        ax.set_xlabel("confidence")
        ax.set_ylabel("scans")
        ax.set_title("how sure the model was", color=TEXT, fontsize=9)
        fig.tight_layout()
        _figure(fig)

    left, right = st.columns(2)
    with left:
        st.subheader("Scans per day")
        days = pd.to_datetime(frame["timestamp"], errors="coerce", utc=True).dt.date
        per_day = days.value_counts().sort_index()
        fig, ax = plt.subplots(figsize=(4.6, 3.0), dpi=130)
        xs = range(len(per_day))
        ax.plot(list(xs), per_day.values, marker="o", color=IRIS, linewidth=2, markersize=4)
        ax.fill_between(list(xs), per_day.values, color=IRIS, alpha=.18)
        ax.set_xticks(list(xs))
        ax.set_xticklabels([str(d)[5:] for d in per_day.index], rotation=0)
        ax.set_ylabel("scans")
        fig.tight_layout()
        _figure(fig)
    with right:
        st.subheader("Input mode")
        modes = frame["mode"].value_counts()
        fig, ax = plt.subplots(figsize=(4.6, 3.0), dpi=130)
        ax.barh([str(m).title() for m in modes.index][::-1], list(modes.values)[::-1],
                color=IRIS_SOFT, height=.5)
        ax.set_xlabel("scans")
        fig.tight_layout()
        _figure(fig)


def _keyword_chart(frame: pd.DataFrame) -> None:
    tokens: Counter[str] = Counter()
    for value in frame["keywords"].fillna(""):
        tokens.update(t for t in str(value).split(";") if t)
    st.subheader("Top evidence tokens")
    if not tokens:
        st.caption("No keywords captured yet.")
        return
    top = dict(tokens.most_common(10))
    fig, ax = plt.subplots(figsize=(9, 3.0), dpi=130)
    ax.barh(list(top)[::-1], list(top.values())[::-1], color=IRIS, height=.62)
    ax.set_xlabel("occurrences across stored scans")
    for i, value in enumerate(list(top.values())[::-1]):
        ax.text(value, i, f" {value}", va="center", color=TEXT, fontsize=8)
    fig.tight_layout()
    _figure(fig)


def _model_panel() -> None:
    metrics = _metrics()
    if not metrics:
        return
    test = metrics.get("test", {})
    cv = metrics.get("cv", {})
    dataset = metrics.get("dataset", {})
    section("Model quality")
    stat_cards([
        ("winner", str(metrics.get("winner", "-")).replace("_", " ").title(),
         "chosen on 5-fold weighted F1", "accent"),
        ("test weighted F1", f"{test.get('weighted_f1', 0):.3f}", "held-out 20% split", "green"),
        ("test accuracy", f"{test.get('accuracy', 0):.3f}",
         f"{dataset.get('test_rows', 0):,} held-out rows", ""),
        ("macro F1", f"{test.get('macro_f1', 0):.3f}", "rare-class sensitive", "amber"),
    ])

    left, right = st.columns([1.15, 1])
    with left:
        st.subheader("Model comparison")
        names = [n for n in cv if isinstance(cv.get(n), dict) and "mean" in cv[n]]
        if names:
            means = [cv[n]["mean"] for n in names]
            errs = [cv[n].get("std", 0) for n in names]
            fig, ax = plt.subplots(figsize=(5.2, 2.9), dpi=130)
            colours = [IRIS if n == metrics.get("winner") else "#4a3f8a" for n in names]
            ax.barh([n.replace("_", " ").title() for n in names][::-1], means[::-1],
                    xerr=errs[::-1], color=colours[::-1], height=.5,
                    error_kw={"ecolor": MUTED, "elinewidth": 1, "capsize": 3})
            ax.set_xlim(min(means) - .05, 1.0)
            ax.set_xlabel("5-fold weighted F1")
            for i, value in enumerate(means[::-1]):
                ax.text(value + .004, i, f"{value:.3f}", va="center", color=TEXT, fontsize=8)
            fig.tight_layout()
            _figure(fig)
    with right:
        st.subheader("Per-class F1")
        per_class = test.get("per_class", {})
        if per_class:
            labels = list(per_class)
            scores = [per_class[l].get("f1", 0) for l in labels]
            fig, ax = plt.subplots(figsize=(5.2, 2.9), dpi=130)
            bars = ax.bar([l.title() for l in labels], scores, width=.5,
                          color=[PALETTE.get(l.upper(), IRIS) for l in labels])
            ax.set_ylim(0, 1.05)
            ax.set_ylabel("F1")
            for bar, score in zip(bars, scores):
                ax.text(bar.get_x() + bar.get_width() / 2, score + .015, f"{score:.3f}",
                        ha="center", color=TEXT, fontsize=8)
            fig.tight_layout()
            _figure(fig)


def _recent_risk(frame: pd.DataFrame) -> None:
    risky = frame[frame["verdict"].isin(["PHISHING", "SUSPICIOUS"])].head(8)
    section("Highest-risk recent scans")
    if risky.empty:
        st.caption("No phishing or suspicious scans stored yet.")
        return
    view = risky[["timestamp", "verdict", "confidence", "snippet", "keywords"]].copy()
    view["confidence"] = (pd.to_numeric(view["confidence"], errors="coerce").fillna(0.0) * 100).round(1)
    stamps = pd.to_datetime(view["timestamp"], errors="coerce", utc=True)
    view["timestamp"] = stamps.dt.tz_convert("Africa/Cairo").dt.strftime("%m-%d %H:%M")
    st.dataframe(
        view, width="stretch", hide_index=True, height=280,
        column_config={
            "timestamp": st.column_config.TextColumn("time (EET)", width=110),
            "verdict": st.column_config.TextColumn("verdict", width=110),
            "confidence": st.column_config.ProgressColumn(
                "conf.", min_value=0, max_value=100, format="%d%%", width=95),
            "snippet": st.column_config.TextColumn("snippet", width=430),
            "keywords": st.column_config.TextColumn("evidence", width=280),
        },
    )


def render() -> None:
    hero("Dashboard",
         "What the scanner has seen so far",
         "Totals, verdict mix, confidence spread and model quality - all read from the "
         "local scan log and the trained artefact's metrics file.",
         ["live from data/scan_history.csv", "5-fold CV", "held-out test", "no cloud calls"])

    rows = read_history(limit=None)
    if not rows:
        st.info("No scans yet. Run one on the Scanner page and the numbers appear here.")
        _model_panel()
        return

    frame = pd.DataFrame(rows)
    frame["confidence"] = pd.to_numeric(frame["confidence"], errors="coerce").fillna(0.0)
    total = len(frame)
    phishing = int((frame["verdict"] == "PHISHING").sum())
    suspicious = int((frame["verdict"] == "SUSPICIOUS").sum())
    safe = int((frame["verdict"] == "SAFE").sum())

    section("Overview")
    stat_cards([
        ("total scans", f"{total}", "since the log was created", "accent"),
        ("phishing", f"{phishing}", f"{phishing / total * 100:.0f}% of scans", "red"),
        ("suspicious", f"{suspicious}", f"{suspicious / total * 100:.0f}% of scans", "amber"),
        ("safe", f"{safe}", f"{safe / total * 100:.0f}% of scans", "green"),
        ("avg confidence", f"{frame['confidence'].mean() * 100:.0f}%", "mean verdict score", ""),
    ])

    section("Scan activity")
    _history_charts(frame)

    section("Evidence")
    _keyword_chart(frame)

    _recent_risk(frame)
    _model_panel()
