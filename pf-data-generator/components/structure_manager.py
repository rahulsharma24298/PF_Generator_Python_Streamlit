import streamlit as st
from utils.file_handling import load_structures, save_structures

def render_structure_manager(inputs, option):
    """Render structure management interface"""
    if option == "📂 Import from Directory" and inputs:
        st.markdown('<div class="subtitle">Step 3: Save Structure</div>', unsafe_allow_html=True)
        st.markdown('<div class="card">', unsafe_allow_html=True)
        
        # Compact form for saving structure using columns
        col1, col2, col3 = st.columns([2, 1, 1])
        
        with col1:
            save_name = st.text_input("💾 Structure name", "", key="save_name", placeholder="Enter a name for this structure")
        
        with col2:
            st.write("")  # Vertical alignment
            if st.button("💾 Save", key="save_button", use_container_width=True):
                if save_name:
                    saved_structures = load_structures()
                    saved_structures[save_name] = inputs
                    save_structures(saved_structures)
                    st.success(f"✅ Structure '{save_name}' saved successfully!")
                else:
                    st.warning("⚠️ Please enter a name before saving.")
        
        with col3:
            # Show count of structures
            saved_structures = load_structures()
            st.metric("Saved Structures", len(saved_structures))
        
        st.markdown('</div>', unsafe_allow_html=True)
        
        return save_name
    
    return ""