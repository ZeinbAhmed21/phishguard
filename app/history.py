"""History page (FR-G5): recent scans, CSV export, confirmed clear."""
from __future__ import annotations

import pandas as pd
import streamlit as st

import config
from utils.storage import clear_history, read_history


def render() -> None:
    st.header("History")
    rows = read_history(limit=config.HISTORY_MAX_ROWS)
    if not rows:
        st.info("No scans yet.")
        return

    frame = pd.DataFrame(rows)
    st.dataframe(frame, use_container_width=True, hide_index=True)

    col1, col2 = st.columns(2)
    with col1:
        st.download_button("Download CSV", data=frame.to_csv(index=False).encode("utf-8"),
                           file_name="phishguard_history.csv", mime="text/csv",
                           use_container_width=True)
    with col2:
        confirm = st.checkbox("I want to delete the whole history")
        if st.button("Clear history", disabled=not confirm, use_container_width=True):
            clear_history()
            st.success("History cleared.")
            st.rerun()
