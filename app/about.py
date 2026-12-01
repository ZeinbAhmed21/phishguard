"""About page (FR-G6): what this is, how it works, how good it is, limits."""
from __future__ import annotations

import json

import streamlit as st

import config
from app.theme import hero, section, stat_cards

STEPS = [
    ("01", "Preprocess", "Lowercase, strip HTML, mask URLs / emails / numbers, tokenise.",
     "utils/preprocess.py"),
    ("02", "Vectorise", "TF-IDF with 1-2 grams, min_df 2, 20k features, fitted on train only.",
     "config.TFIDF_PARAMS"),
    ("03", "Classify", "Logistic Regression returns a probability for each of the three classes.",
     "models/phishing_model.joblib"),
    ("04", "Decide", "Probabilities map onto three bands: PHISHING >= .70, SUSPICIOUS >= .50, SAFE.",
     "config.PHISHING_THRESHOLD"),
    ("05", "Explain", "A curated lexicon highlights evidence words; links are scored on lexical signals.",
     "utils/lexicon.py"),
    ("06", "Record", "Every scan is written to history and to a structured run log under one run_id.",
     "utils/storage.py"),
]

STACK = ["Python 3", "scikit-learn", "pandas", "NumPy", "Streamlit", "matplotlib",
         "joblib", "pytest", "Jupyter"]


def _step_cards() -> None:
    for start in range(0, len(STEPS), 3):
        cols = st.columns(3)
        for col, (num, title, body, where) in zip(cols, STEPS[start:start + 3]):
            with col:
                st.markdown(
                    f'<div class="phish-card"><div class="chip">step {num}</div>'
                    f"<h4 style=\"margin-top:10px\">{title}</h4>"
                    f'<div class="hint">{body}</div>'
                    f'<div class="hint" style="margin-top:8px"><code>{where}</code></div></div>',
                    unsafe_allow_html=True,
                )


def _metrics_panel() -> None:
    if not config.METRICS_PATH.exists():
        return
    metrics = json.loads(config.METRICS_PATH.read_text(encoding="utf-8"))
    test = metrics.get("test", {})
    dataset = metrics.get("dataset", {})
    section("Measured quality")
    stat_cards([
        ("test accuracy", f"{test.get('accuracy', 0) * 100:.2f}%",
         f"{dataset.get('test_rows', 0):,} held-out rows", "green"),
        ("weighted F1", f"{test.get('weighted_f1', 0):.4f}", "the model-selection metric", "accent"),
        ("macro F1", f"{test.get('macro_f1', 0):.4f}", "penalises rare-class misses", "amber"),
        ("vocabulary", f"{metrics.get('tfidf', {}).get('vocab_size', 0):,}", "TF-IDF features", ""),
    ])
    per_class = test.get("per_class", {})
    if per_class:
        st.markdown(
            '<div class="phish-card"><h4>Per-class performance</h4>'
            '<div class="hint">Precision / recall / F1 on the held-out split.</div></div>',
            unsafe_allow_html=True,
        )
        st.dataframe(
            [{"class": label.title(),
              "precision": round(v.get("precision", 0), 3),
              "recall": round(v.get("recall", 0), 3),
              "f1": round(v.get("f1", 0), 3),
              "support": int(v.get("support", 0))} for label, v in per_class.items()],
            use_container_width=True, hide_index=True,
        )
    st.caption("Full numbers: models/model_metrics.json, models/model_card.md, "
               "docs/confusion_matrix.png and outputs/final_report.md.")


def render() -> None:
    hero("About",
         "A teaching project, built end to end",
         "PhishGuard classifies an email, an SMS or a URL as phishing, spam or safe, shows "
         "how sure it is and which words drove the call. Built for the Sprints AI & Machine "
         "Learning Boot Camp graduation sprint.",
         ["3-class classifier", "explainable evidence", "local only", "no API keys"])

    section("The problem")
    st.markdown(
        '<div class="phish-card"><h4>Why this exists</h4>'
        '<div class="hint">Phishing is still the cheapest way into an account. The tell is '
        "almost always in the text: urgency, a lookalike domain, a credential request. "
        "PhishGuard turns that instinct into a reproducible pipeline - a model you can "
        "measure, and evidence a person can check.</div></div>",
        unsafe_allow_html=True,
    )

    section("How it works")
    _step_cards()

    diagram = config.DOCS_DIR / "architecture.png"
    if diagram.exists():
        st.image(str(diagram), caption="End-to-end prediction flow")

    _metrics_panel()

    section("Dataset")
    st.markdown(
        '<div class="phish-card"><h4>Two public corpora, deduplicated</h4>'
        '<div class="hint">A public mirror of the Kaggle phishing-email corpus (18,634 rows) '
        "plus the SMS Spam Collection (5,574 rows), merged, de-duplicated and split 80/20 "
        "with a fixed random state. The gold set used for error analysis is held out of "
        "training. Details and licensing: <code>data/DATA_CARD.md</code>.</div></div>",
        unsafe_allow_html=True,
    )

    section("Known limitations")
    cols = st.columns(2)
    limits = [
        ("English only", "Trained on English corpora; other languages are out of scope."),
        ("Patterns age", "New phishing wording drifts away from the training distribution."),
        ("Spam vs phishing", "The classes overlap; borderline marketing mail can land either way."),
        ("Links are never visited", "URL mode scores lexical signals only - it does not fetch the page."),
    ]
    for col, (title, body) in zip(cols * 2, limits):
        with col:
            st.markdown(f'<div class="phish-card"><h4>{title}</h4>'
                        f'<div class="hint">{body}</div></div>', unsafe_allow_html=True)

    st.markdown(
        '<div class="phish-card"><h4>Not a security control</h4>'
        '<div class="hint">False negatives are possible. Treat a SAFE verdict as "nothing '
        'suspicious found", never as a guarantee.</div></div>',
        unsafe_allow_html=True,
    )

    section("Stack")
    st.markdown(
        '<div class="chip-row">'
        + "".join(f'<span class="chip muted">{item}</span>' for item in STACK)
        + "</div>",
        unsafe_allow_html=True,
    )

    section("Author")
    st.markdown(
        '<div class="phish-card"><h4>Zeinab Ahmed</h4>'
        '<div class="hint">Faculty of Computers &amp; Information, Helwan National University<br>'
        "Sprints AI &amp; Machine Learning Boot Camp - graduation project, Sprint 3 "
        "(Introduction to Agentic AI)</div></div>",
        unsafe_allow_html=True,
    )
