"""Scanner page (FR-G3): paste, analyse, see verdict, gauge and evidence."""
from __future__ import annotations

import html
import json
import re

import streamlit as st

import config
from app.theme import (VERDICT_HEX, gauge, hero, prob_bars, section,
                       verdict_banner)
from utils.predict import predict
from utils.storage import append_scan

MODES = {"Email": "email", "SMS": "sms", "URL": "url"}

# Each example is a real, self-contained input the visitor can load in one click.
GALLERY: list[dict] = [
    {
        "title": "PayPal phish",
        "kind": "email",
        "tag": "credential theft",
        "text": ("Subject: URGENT: Your PayPal account will be suspended in 24 hours\n"
                 "From: service@paypa1-support.com\n\n"
                 "Dear Customer,\n\nWe detected unusual activity on your PayPal account. "
                 "Your account has been limited. To restore access you must verify your "
                 "identity within 24 hours by clicking the secure link below:\n\n"
                 "http://paypa1-secure-login.com/verify-account\n\n"
                 "Failure to act will result in permanent account closure.\n\n"
                 "PayPal Security Team"),
    },
    {
        "title": "Prize spam",
        "kind": "email",
        "tag": "bulk marketing",
        "text": ("Subject: CONGRATULATIONS! You are our lucky winner\n\n"
                 "You have been selected to receive a free iPhone 15 and a $1000 gift card. "
                 "Claim your prize now by replying with your full name, address and phone "
                 "number. Offer valid for 48 hours only!"),
    },
    {
        "title": "Class notice",
        "kind": "email",
        "tag": "legitimate",
        "text": ("Subject: Lab session moved to 10:00\nFrom: hana.mostafa@uni.edu.eg\n\n"
                 "Hi Zeinab,\n\nthe machine learning lab moved to 10:00 tomorrow in room "
                 "B204. Bring your notebook and the dataset from last week.\n\n"
                 "See you there,\nDr. Hana"),
    },
    {
        "title": "Smishing SMS",
        "kind": "sms",
        "tag": "account takeover",
        "text": ("Your account is suspended. Verify now: "
                 "http://paypa1-secure-login.com/verify"),
    },
    {
        "title": "Lookalike URL",
        "kind": "url",
        "tag": "typosquat",
        "text": "http://paypa1-secure-login.com/verify-account",
    },
    {
        "title": "Clean URL",
        "kind": "url",
        "tag": "control",
        "text": "https://www.github.com/microsoft/vscode",
    },
]


def highlight(text: str, keywords: list[str]) -> str:
    """Escape the input first (NFR-D3), then wrap the matched evidence words."""
    safe = html.escape(text)
    for keyword in sorted(keywords, key=len, reverse=True):
        pattern = re.compile(rf"(?i)({re.escape(html.escape(keyword))})")
        safe = pattern.sub(r'<span class="phish-kw">\1</span>', safe)
    return safe


def _load_example(text: str, label: str) -> None:
    """Button callback: fill the textarea and switch the input-type radio."""
    st.session_state["scanner_text"] = text
    st.session_state["mode_radio"] = label


def _keyword_chips(text: str, keywords: list[str]) -> str:
    """Evidence chips with an occurrence count for each matched token."""
    lowered = text.lower()
    chips = []
    for keyword in keywords:
        count = lowered.count(keyword.lower())
        suffix = f'<span class="count">x{count}</span>' if count > 1 else ""
        chips.append(f'<span class="chip">{html.escape(keyword)}{suffix}</span>')
    return f'<div class="chip-row">{"".join(chips)}</div>'


def _signal_cards(signals: list[dict]) -> None:
    """URL signal cards, coloured by severity."""
    for item in signals:
        strong = item["name"] in config.URL_STRONG_SIGNALS
        cls = "strong" if strong else "support"
        badge = "strong" if strong else "supporting"
        colour = VERDICT_HEX["PHISHING"] if strong else VERDICT_HEX["SUSPICIOUS"]
        st.markdown(
            f'<div class="evidence-item {cls}"><div class="name">{html.escape(item["name"])} '
            f'<span class="chip {"red" if strong else "amber"}" style="margin-left:6px">'
            f'{badge}</span></div>'
            f'<div class="detail" style="color:{colour}">{html.escape(str(item["detail"]))}</div></div>',
            unsafe_allow_html=True,
        )


def _render_result(result: dict, original: str) -> None:
    left, right = st.columns([2.05, 1])
    with left:
        st.markdown(verdict_banner(result["verdict"], result["confidence"], result["mode"]),
                    unsafe_allow_html=True)
        tokens = len(str(result.get("cleaned", "")).split())
        st.markdown(
            '<div class="chip-row">'
            f'<span class="chip muted">mode: {html.escape(result["mode"])}</span>'
            f'<span class="chip muted">chars: {len(original):,}</span>'
            f'<span class="chip muted">tokens: {tokens:,}</span>'
            f'<span class="chip muted">run: {html.escape(result["run_id"][:8])}</span>'
            "</div>",
            unsafe_allow_html=True,
        )
        section("Class probabilities")
        st.markdown(f'<div class="phish-card">{prob_bars(result["probabilities"])}</div>',
                    unsafe_allow_html=True)
    with right:
        st.markdown(f'<div class="phish-card">{gauge(result["confidence"], result["verdict"])}</div>',
                    unsafe_allow_html=True)
        band = (f"phishing >= {config.PHISHING_THRESHOLD:.2f} &middot; "
                f"suspicious >= {config.SUSPICIOUS_THRESHOLD:.2f}")
        st.markdown(f'<div class="phish-card"><h4>Decision band</h4>'
                    f'<div class="hint">{band}</div></div>', unsafe_allow_html=True)

    section("Evidence")
    if result["keywords"]:
        st.markdown(f'<div class="phish-card"><h4>Tokens that drove the verdict</h4>'
                    f'{_keyword_chips(original, result["keywords"])}'
                    '<div class="hint" style="margin-top:10px">Matched against the curated '
                    "phishing lexicon, then highlighted in the input below.</div></div>",
                    unsafe_allow_html=True)
        st.markdown(f'<div class="phish-input">{highlight(original, result["keywords"])}</div>',
                    unsafe_allow_html=True)
    else:
        st.markdown('<div class="phish-card"><h4>No suspicious tokens</h4>'
                    '<div class="hint">The lexicon found no phishing vocabulary in this input, '
                    "so the verdict rests on the TF-IDF model alone.</div></div>",
                    unsafe_allow_html=True)
        st.markdown(f'<div class="phish-input">{html.escape(original)}</div>',
                    unsafe_allow_html=True)

    if result.get("signals"):
        section("Link signals")
        _signal_cards(result["signals"])

    section("What to do")
    advice = {
        "PHISHING": ["Do not click any link or open any attachment.",
                     "Do not reply, call the number or pay anything.",
                     "Report it to your provider's abuse address and delete it.",
                     "If you already entered credentials, change that password now and turn on 2FA."],
        "SUSPICIOUS": ["Do not act from this message alone.",
                       "Open the service from your own bookmark, never from the link.",
                       "Confirm with the sender through a channel you already trust.",
                       "Look for the same request arriving from a second channel - that is a red flag."],
        "SPAM": ["Ignore and delete; no action is required.",
                 "Do not reply to unsubscribe from an unverified sender.",
                 "Never buy from a link in unsolicited bulk mail."],
        "SAFE": ["No phishing pattern found, but stay careful with money requests.",
                 "Type the address yourself instead of following links in mail.",
                 "Keep 2FA on for the accounts that matter."],
    }.get(result["verdict"], [])
    items = "".join(f"<li>{html.escape(item)}</li>" for item in advice)
    st.markdown(f'<div class="advice"><h4>Recommended next steps</h4><ul>{items}</ul></div>',
                unsafe_allow_html=True)

    with st.expander("Raw result (JSON)"):
        st.code(json.dumps({k: v for k, v in result.items() if k != "cleaned"},
                           indent=2, ensure_ascii=False), language="json")
        st.caption(f"run_id: `{result['run_id']}` - every stage of this scan is in "
                   "outputs/run_logs.jsonl")


def render() -> None:
    hero("Scanner",
         "Check a suspicious message before you trust it",
         "Paste an email, an SMS or a link. PhishGuard returns a verdict, a confidence "
         "score, the exact words that drove the call and what to do next.",
         ["TF-IDF 1-2 grams", "Logistic Regression", "test F1 0.964", "20k features"])

    section("Input type")
    label = st.radio("Input type", list(MODES), horizontal=True, index=0,
                     key="mode_radio", label_visibility="collapsed")

    section("Try a sample")
    st.caption("One click loads a realistic case. Nothing is sent anywhere - every scan "
               "runs locally against the bundled model.")
    for start in range(0, len(GALLERY), 3):
        cols = st.columns(3)
        for col, item in zip(cols, GALLERY[start:start + 3]):
            with col:
                st.button(item["title"], key=f"ex-{item['title']}", help=item["tag"],
                          use_container_width=True,
                          on_click=_load_example, args=(item["text"], item["kind"].title()))

    section("Message")
    text = st.text_area("Paste the message or link", key="scanner_text", height=210,
                        placeholder="e.g. URGENT: your account will be suspended in 24 hours...")
    counter = st.empty()
    counter.caption(f"{len(text or ''):,} characters  ·  minimum {config.MIN_INPUT_CHARS}  "
                    f"·  maximum {config.MAX_INPUT_CHARS:,}")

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
        section("Result")
        _render_result(result, original)

