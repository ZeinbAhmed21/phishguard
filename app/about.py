"""About page (FR-G6): what this is, how it works, limitations."""
from __future__ import annotations

import streamlit as st

import config


def render() -> None:
    st.header("About PhishGuard")
    st.markdown(
        """
PhishGuard is a teaching project for the Sprints AI & Machine Learning Boot Camp
graduation sprint. It classifies an email, an SMS or a URL as **phishing**, **spam**
or **safe**, shows a confidence score and highlights the words that drove the verdict.
"""
    )
    st.subheader("How it works")
    st.markdown(
        """
1. **Preprocess** - lowercase, strip HTML, mask URLs / emails / numbers, tokenise.
2. **Vectorise** - TF-IDF with 1-2 grams, fitted on the training split only.
3. **Classify** - the winning classical model (Logistic Regression) returns class probabilities.
4. **Decide** - probabilities map onto three bands: PHISHING (>= 0.70), SUSPICIOUS (0.50-0.70), SAFE.
5. **Explain** - a curated lexicon highlights the evidence words; URLs are scored on lexical signals.
6. **Record** - every scan is written to history and to a structured run log under one run_id.
"""
    )
    diagram = config.DOCS_DIR / "architecture.png"
    if diagram.exists():
        st.image(str(diagram), caption="End-to-end prediction flow")

    st.subheader("Known limitations")
    st.markdown(
        """
- English only, and trained on patterns up to the dataset's publication date.
- Spam and phishing overlap; borderline marketing mail can land in either.
- URL mode scores lexical signals only - it never visits the link.
- A teaching project, not a production security control: false negatives are possible.
"""
    )
    st.subheader("Author")
    st.markdown("**Zeinab Ahmed** - Faculty of Computers & Information, Helwan National University\n\n"
                "Supervisor: Sprints AI & Machine Learning Boot Camp instructional team")
