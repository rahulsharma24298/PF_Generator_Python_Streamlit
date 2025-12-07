import streamlit as st
import pandas as pd
import os
import json

# ==============================
# CONFIG & STYLING
# ==============================
st.set_page_config(page_title="PF Data Maker", layout="wide")

st.markdown("""
    <style>
        .title {
            font-size: 32px;
            font-weight: bold;
            color: #2E86C1;
            text-align: center;
            margin-bottom: 20px;
        }
        .subtitle {
            font-size: 20px;
            font-weight: 600;
            color: #117A65;
            margin-top: 10px;
            margin-bottom: 10px;
        }
        .card {
            padding: 20px;
            border-radius: 12px;
            background-color: #F8F9F9;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            margin-bottom: 20px;
        }
        .key-col {
            font-weight: bold;
            color: #1F618D;
            padding-top: 7px;
        }
    </style>
""", unsafe_allow_html=True)

# ==============================
# APP TITLE
# ==============================
st.markdown('<div class="title">📊 PF Data Generator</div>', unsafe_allow_html=True)
st.markdown("Easily import CSV, map columns with values, save reusable structures, and generate new Excel files.")

# ==============================
# IMPORT / EXISTING STRUCTURE
# ==============================
st.markdown('<div class="subtitle">Step 1: Choose Input Source</div>', unsafe_allow_html=True)

option = st.radio(
    "Select Mode",
    ["📂 Import from Directory", "🗂 Use Existing Structure"],
    horizontal=True
)

IMPORT_DIR = r"R:\PYTHON\PF_MAKER"
STRUCTURE_FILE = "saved_structures.json"

# Load structures if any
if os.path.exists(STRUCTURE_FILE):
    with open(STRUCTURE_FILE, "r") as f:
        saved_structures = json.load(f)
else:
    saved_structures = {}

df = None

# ==============================
# OPTION 1: IMPORT FILE
# ==============================
if option == "📂 Import from Directory":
    st.markdown('<div class="card">', unsafe_allow_html=True)

    files = [f for f in os.listdir(IMPORT_DIR) if f.endswith(".csv")]
    selected_file = st.selectbox("Select CSV from directory:", files)

    if selected_file:
        file_path = os.path.join(IMPORT_DIR, selected_file)
        df = pd.read_csv(file_path)
        st.success(f"✅ Loaded file: {selected_file}")
        st.dataframe(df.head())

    st.markdown('</div>', unsafe_allow_html=True)

# ==============================
# OPTION 2: USE EXISTING STRUCTURE
# ==============================
elif option == "🗂 Use Existing Structure":
    st.markdown('<div class="card">', unsafe_allow_html=True)

    if saved_structures:
        chosen_structure = st.selectbox("Pick a saved structure", list(saved_structures.keys()))
        inputs = saved_structures[chosen_structure]
        st.success(f"✅ Loaded structure: {chosen_structure}")
    else:
        st.warning("⚠️ No saved structures found.")
        inputs = {}

    st.markdown('</div>', unsafe_allow_html=True)

# ==============================
# STEP 2: MAP COLUMNS
# ==============================
if df is not None:
    st.markdown('<div class="subtitle">Step 2: Define Column Values</div>', unsafe_allow_html=True)
    st.markdown('<div class="card">', unsafe_allow_html=True)

    row_count = st.number_input("🔢 Number of Rows to Generate", min_value=1, value=1, step=1)

    inputs = {}
    for col in df.columns:
        c1, c2 = st.columns([2,3])
        with c1:
            st.markdown(f'<div class="key-col">{col}</div>', unsafe_allow_html=True)
        with c2:
            default_val = str(df[col].iloc[0]) if not df.empty else ""
            inputs[col] = st.text_input(" ", value=default_val, key=col)

    st.markdown('</div>', unsafe_allow_html=True)

    # ==============================
    # STEP 3: SAVE STRUCTURE
    # ==============================
    st.markdown('<div class="subtitle">Step 3: Save or Generate</div>', unsafe_allow_html=True)
    st.markdown('<div class="card">', unsafe_allow_html=True)

    save_name = st.text_input("💾 Enter structure name to save", "")

    if st.button("Save Structure"):
        if save_name:
            saved_structures[save_name] = inputs
            with open(STRUCTURE_FILE, "w") as f:
                json.dump(saved_structures, f, indent=4)
            st.success(f"✅ Structure '{save_name}' saved successfully!")
        else:
            st.warning("⚠️ Please enter a name before saving.")

    # ==============================
    # STEP 4: GENERATE FILE
    # ==============================
    if st.button("📥 Generate Excel"):
        new_df = pd.DataFrame([inputs] * row_count)

        # Sequential filename
        base_name = save_name if save_name else "PF_Generated"
        i = 1
        while os.path.exists(f"{base_name}_{i}.xlsx"):
            i += 1
        output_file = f"{base_name}_{i}.xlsx"

        new_df.to_excel(output_file, index=False)
        st.success(f"✅ File generated: {output_file}")

        with open(output_file, "rb") as f:
            st.download_button("⬇️ Download Excel", f, file_name=output_file)

    st.markdown('</div>', unsafe_allow_html=True)
