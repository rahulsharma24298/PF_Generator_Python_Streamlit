import streamlit as st
from utils.styling import apply_custom_styles
from components.header import render_header
from components.file_selector import render_file_selector
from components.parameter_mapper import render_parameter_mapper
from components.generator import render_generator

# ==============================
# APP CONFIGURATION
# ==============================
st.set_page_config(page_title="PF Data Maker", layout="wide")
apply_custom_styles()

# ==============================
# MAIN APPLICATION
# ==============================
def main():
    render_header()
    
    # Step 1: File selection
    df, inputs, option, selected_file = render_file_selector()
    
    # Step 2: Parameter mapping
    if df is not None:
        inputs = render_parameter_mapper(df, inputs)
    
    # Step 3: File generation
    save_name = ""
    if option == "📂 Import from Directory" and selected_file:
        save_name = selected_file.replace('.csv', '') if selected_file else "PF_Output"
    
    # Debug: Show what we're passing to generator
    with st.expander("Debug: Generator Inputs", expanded=False):
        st.write("Save name:", save_name)
        st.write("Inputs keys:", list(inputs.keys()) if inputs else "No inputs")
    
    render_generator(inputs, save_name)

if __name__ == "__main__":
    main()