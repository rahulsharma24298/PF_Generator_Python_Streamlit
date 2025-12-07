import streamlit as st
import pandas as pd

def render_column_mapper(df, inputs):
    """Render column mapping interface with efficient space usage"""
    if df is not None:
        st.markdown('<div class="subtitle">Step 2b: Define Column Values</div>', unsafe_allow_html=True)
        st.markdown('<div class="card">', unsafe_allow_html=True)
        
        # Use columns to make better use of horizontal space
        col1, col2 = st.columns([1, 2])
        
        with col1:
            row_count = st.number_input("🔢 Number of Rows to Generate", min_value=1, value=1, step=1, key="row_count")
        
        with col2:
            st.info("💡 Enter values for each column. Mapped values will be used from Step 2a.")
        
        # Create a more compact form for column mapping with multiple columns
        st.markdown("**Column Values:**")
        
        # Calculate how many columns we can fit based on content
        num_columns = 2  # Start with 2 columns
        
        # Check if we have many short fields that could fit in more columns
        if len(df.columns) > 6:
            # Calculate average field name length
            avg_length = sum(len(str(col)) for col in df.columns) / len(df.columns)
            if avg_length < 10:  # Short field names
                num_columns = 3
            if avg_length < 6 and len(df.columns) > 12:  # Very short field names
                num_columns = 4
        
        # Create columns for the input fields
        columns = st.columns(num_columns)
        
        for i, col in enumerate(df.columns):
            col_idx = i % num_columns
            
            # Check if this parameter has been mapped
            mapped_key = f"{col}_mapped"
            if mapped_key in inputs:
                # Use the mapped value
                default_val = inputs[mapped_key]["mapped_value"]
                disabled = True
                help_text = "Value mapped from resultset (editing disabled)"
            else:
                # Use the original default value
                default_val = str(df[col].iloc[0]) if not df.empty else ""
                disabled = False
                help_text = None
            
            with columns[col_idx]:
                # Use a custom HTML structure to keep key and value together
                st.markdown(f"""
                    <div class="kv-pair">
                        <div class="kv-key">{col}</div>
                        <div class="kv-value">
                """, unsafe_allow_html=True)
                
                inputs[col] = st.text_input(
                    " ", 
                    value=default_val, 
                    key=f"col_input_{i}",
                    label_visibility="collapsed",
                    disabled=disabled,
                    help=help_text
                )
                
                st.markdown("</div></div>", unsafe_allow_html=True)
        
        st.markdown('</div>', unsafe_allow_html=True)
        return inputs, row_count
    
    return inputs, 1