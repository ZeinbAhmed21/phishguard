"""Scanner page (FR-G3): paste, analyse, see verdict + evidence."""
from __future__ import annotations

import html
import re

import streamlit as st

import config
from app.theme import verdict_banner
from utils.predict import predict
from utils.storage import append_scan

MODES = {"Email": "email", "SMS": "sms", "URL": "url"}
EXAMPLES = {
    "email": ("URGENT: Your PayPal account will be suspended in 24 hours. Click here "
              "immediately to verify your identity: http://paypa1-secure-login.com/verify"),
    "sms": "WIN A FREE iPhone 15! You have been selected as today's lucky winner. Reply YES now.",
    "url": "http://paypa1-secure-login.com/verify-account",
}


def highlight(text: str, keywords: list[str]) -> str:
    """Escape the input first (NFR-D3), then wrap the matched evidence words."""
    safe = html.escape(text)
    for keyword in sorted(keywords, key=len, reverse=True):
        pattern = re.compile(rf"(?i)({re.escape(html.escape(keyword))})")
        safe = pattern.sub(r'<span class="phish-kw">\1</span>', safe)
    return safe


def _render_result(result: dict, original: str) -> None:
    st.markdown(verdict_banner(result["verdict"], result["confidence"], result["mode"]),
                unsafe_allow_html=True)
    if result["keywords"]:
        st.markdown("**Evidence - suspicious tokens found in the input**")
        st.markdown(f'<div class="phish-input">{highlight(original, result["keywords"])}</div>',
                    unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="phish-input">{html.escape(original)}</div>',
                    unsafe_allow_html=True)

    if result.get("signals"):
        st.markdown("**URL signals**")
        for item in result["signals"]:
            st.markdown(f"- `{item['name']}` - {item['detail']}")

    with st.expander("Full probability distribution"):
        for label, value in sorted(result["probabilities"].items(), key=lambda kv: -kv[1]):
            st.progress(min(1.0, float(value)), text=f"{label}: {value * 100:.1f}%")
        st.caption(f"run_id: `{result['run_id']}`")
    st.caption(f"run_id: `{result['run_id']}` - every step of this scan is in "
               "outputs/run_logs.jsonl")


def render() -> None:
    st.header("Scanner")
    st.caption("Paste a suspicious email, SMS or URL. PhishGuard returns a verdict, "
               "a confidence score and the exact words that drove the call.")

    col1, col2 = st.columns([2, 1])
    with col1:
        label = st.radio("Input type", list(MODES), horizontal=True, index=0)
    with col2:
        if st.button("Try an example", use_container_width=True):
            st.session_state["scanner_text"] = EXAMPLES[MODES[label]]

    text = st.text_area("Paste the message or link", key="scanner_text", height=200,
                        placeholder="e.g. URGENT: your account will be suspended...")

    if st.button("Analyze", type="primary"):
        cleaned = (text or "").strip()
        if not cleaned:
            st.info("Please enter some text to scan.")
            return
        if len(cleaned) < config.MIN_INPUT_CHARS:
            st.warning("Too short to classify reliably - paste at least "
                       f"{config.MIN_INPUT_CHARS} characters.")
            return
        if len(cleaned) > config.MAX_INPUT_CHARS:
            st.warning(f"Input truncated to {config.MAX_INPUT_CHARS:,} characters.")
            cleaned = cleaned[: config.MAX_INPUT_CHARS]

        result = predict(cleaned, mode=MODES[label])
        append_scan(mode=MODES[label], text=cleaned, verdict=result["verdict"],
                    confidence=result["confidence"], keywords=result["keywords"],
                    run_id=result["run_id"])
        st.session_state["last_result"] = (result, cleaned)

    if "last_result" in st.session_state:
        result, original = st.session_state["last_result"]
        _render_result(result, original)
