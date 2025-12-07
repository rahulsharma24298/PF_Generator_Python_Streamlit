import streamlit as st
import pandas as pd
import os
from config import IMPORT_DIR

def render_file_selector():
    """Render file selection interface"""
    st.markdown('<div class="subtitle">Step 1: Choose Input Source</div>', unsafe_allow_html=True)
    
    option = st.radio(
        "Select Mode",
        ["📂 Import from Directory", "🗂 Use Existing Structure"],
        horizontal=True
    )
    
    df = None
    inputs = {}
    selected_file = None
    
    if option == "📂 Import from Directory":
        st.markdown('<div class="card">', unsafe_allow_html=True)
        
        # Show current directory being scanned
        st.info(f"Looking for CSV files in: {IMPORT_DIR}")
        
        files = [f for f in os.listdir(IMPORT_DIR) if f.endswith(".csv")]
        if files:
            selected_file = st.selectbox("Select CSV from directory:", files, key="file_selector")
            
            if selected_file:
                file_path = os.path.join(IMPORT_DIR, selected_file)
                try:
                    df = pd.read_csv(file_path)
                    
                    # Show file info in a compact way
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("File", selected_file)
                    with col2:
                        st.metric("Rows", len(df))
                    with col3:
                        st.metric("Columns", len(df.columns))
                    
                    # Show a compact preview
                    with st.expander("Preview Data", expanded=False):
                        st.dataframe(df.head(), width='stretch')
                except Exception as e:
                    st.error(f"Error reading file {selected_file}: {str(e)}")
        else:
            st.warning("No CSV files found in the directory.")
            st.info("Files in directory:")
            try:
                all_files = os.listdir(IMPORT_DIR)
                for file in all_files:
                    st.write(f"- {file}")
            except Exception as e:
                st.error(f"Could not list directory contents: {e}")
            
        st.markdown('</div>', unsafe_allow_html=True)
        
    elif option == "🗂 Use Existing Structure":
        st.markdown('<div class="card">', unsafe_allow_html=True)
        
        from utils.file_handling import load_structures
        saved_structures = load_structures()
        
        if saved_structures:
            # Use columns for a more compact layout
            col1, col2 = st.columns([2, 1])
            
            with col1:
                chosen_structure = st.selectbox("Pick a saved structure", list(saved_structures.keys()), key="structure_selector")
            
            with col2:
                if st.button("🗑️ Delete", key="delete_structure"):
                    del saved_structures[chosen_structure]
                    from utils.file_handling import save_structures
                    save_structures(saved_structures)
                    st.rerun()
            
            inputs = saved_structures[chosen_structure]
            
            # Display structure preview in a compact way
            with st.expander("Structure Preview", expanded=False):
                num_columns = 3
                columns = st.columns(num_columns)
                
                for i, (key, value) in enumerate(inputs.items()):
                    col_idx = i % num_columns
                    with columns[col_idx]:
                        st.text_input(
                            key,
                            value=value,
                            disabled=True,
                            key=f"preview_{key}"
                        )
        else:
            st.warning("⚠️ No saved structures found.")
            inputs = {}
            
        st.markdown('</div>', unsafe_allow_html=True)
    
    return df, inputs, option, selected_file