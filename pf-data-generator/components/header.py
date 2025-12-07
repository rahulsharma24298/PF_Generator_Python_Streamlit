import streamlit as st

def render_header():
    """Render the application header"""
    st.markdown('<div class="title">📊 PF Data Generator</div>', unsafe_allow_html=True)
    st.markdown("Easily import CSV, map columns with values, save reusable structures, and generate new Excel files.")
