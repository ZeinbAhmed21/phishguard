"""Sidebar navigation and page routing (FR-G2)."""
from __future__ import annotations

import json

import streamlit as st

import config
from app import about, dashboard, history, scanner, theme

PAGES = {
    "Scanner": scanner.render,
    "Dashboard": dashboard.render,
    "History": history.render,
    "About": about.render,
}


def _model_badge() -> None:
    """Small 'model loaded' indicator with the held-out F1 (FR-G2)."""
    if not config.MODEL_PATH.exists():
        st.sidebar.error("Model not found. Run `python train_model.py` first.")
        return
    f1 = None
    if config.METRICS_PATH.exists():
        metrics = json.loads(config.METRICS_PATH.read_text(encoding="utf-8"))
        f1 = metrics.get("test", {}).get("weighted_f1")
    st.sidebar.success("model loaded ✓" + (f"  ·  test F1 {f1:.3f}" if f1 else ""))


def main() -> None:
    st.set_page_config(page_title="PhishGuard", page_icon="🛡️", layout="wide",
                       initial_sidebar_state="expanded")
    theme.inject()
    st.sidebar.title("🛡️ PhishGuard")
    st.sidebar.caption("Phishing, spam and safe-link triage")
    _model_badge()
    requested = str(st.query_params.get("page", "")).strip().title()
    default_index = list(PAGES).index(requested) if requested in PAGES else 0
    choice = st.sidebar.radio("Pages", list(PAGES), index=default_index,
                              label_visibility="collapsed")
    st.sidebar.divider()
    st.sidebar.caption("Sprints AI & ML Boot Camp - graduation project")
    PAGES[choice]()
