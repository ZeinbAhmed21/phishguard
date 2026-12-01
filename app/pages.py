"""Sidebar navigation and page routing (FR-G2)."""
from __future__ import annotations

import json

import streamlit as st

import config
from app import about, dashboard, history, scanner, theme
from utils.storage import read_history

PAGES = {
    "Scanner": scanner.render,
    "Dashboard": dashboard.render,
    "History": history.render,
    "About": about.render,
}


def _model_badge() -> None:
    """Model status card: artefact present + the held-out F1 (FR-G2)."""
    if not config.MODEL_PATH.exists():
        st.sidebar.error("Model not found. Run `python train_model.py` first.")
        return
    f1 = accuracy = None
    if config.METRICS_PATH.exists():
        metrics = json.loads(config.METRICS_PATH.read_text(encoding="utf-8"))
        f1 = metrics.get("test", {}).get("weighted_f1")
        accuracy = metrics.get("test", {}).get("accuracy")
    rows = [
        '<div class="phish-card" style="margin-bottom:10px">'
        '<div class="label" style="font-size:.68rem;letter-spacing:.14em;text-transform:uppercase;'
        'color:#b3a9d9;font-weight:700">model</div>'
        '<div style="font-weight:800;color:#8bf0c4;margin-top:4px">loaded</div>'
        '<div class="hint">logistic regression · TF-IDF 20k</div>'
    ]
    if f1:
        rows.append(f'<div class="hint">test F1 <b style="color:#b3a6ff">{f1:.3f}</b>'
                    f'{" · acc " + format(accuracy, ".3f") if accuracy else ""}</div>')
    rows.append("</div>")
    st.sidebar.markdown("".join(rows), unsafe_allow_html=True)


def _scan_badge() -> None:
    try:
        total = len(read_history(limit=None))
    except Exception:  # noqa: BLE001 - the sidebar must never break a page
        total = 0
    st.sidebar.markdown(
        '<div class="phish-card" style="margin-bottom:10px">'
        '<div class="label" style="font-size:.68rem;letter-spacing:.14em;text-transform:uppercase;'
        'color:#b3a9d9;font-weight:700">scans stored</div>'
        f'<div style="font-size:1.5rem;font-weight:800;color:#b3a6ff">{total}</div>'
        '<div class="hint">local CSV · snippet only</div></div>',
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="PhishGuard", page_icon="🛡️", layout="wide",
                       initial_sidebar_state="expanded")
    theme.inject()
    st.sidebar.markdown(
        '<div style="font-size:1.5rem;font-weight:800;letter-spacing:.3px">PhishGuard</div>'
        '<div style="color:#b3a9d9;font-size:.82rem;margin:2px 0 14px 0">'
        "Phishing, spam and safe-link triage</div>",
        unsafe_allow_html=True,
    )
    _model_badge()
    _scan_badge()
    requested = str(st.query_params.get("page", "")).strip().title()
    default_index = list(PAGES).index(requested) if requested in PAGES else 0
    choice = st.sidebar.radio("Pages", list(PAGES), index=default_index,
                              label_visibility="collapsed")
    st.sidebar.divider()
    st.sidebar.caption("Sprints AI & ML Boot Camp · graduation project")
    st.sidebar.caption("Zeinab Ahmed · Helwan National University")
    PAGES[choice]()
    theme.footer("Every verdict is reproducible: one run_id per scan, logged to "
                 "outputs/run_logs.jsonl.")
