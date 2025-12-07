import streamlit as st
import pandas as pd
import os
import re
from config import IMPORT_DIR, RESULTSET_FILE

def extract_numeric_value(text):
    """Extract numeric value from text using regex"""
    if pd.isna(text):
        return None
    text_str = str(text)
    # Look for 4-5 digit numbers (strike prices)
    match = re.search(r'(\d{4,5})', text_str)
    return int(match.group(1)) if match else None

def extract_option_type(text):
    """Extract option type (CE/PE) from text"""
    if pd.isna(text):
        return None
    text_str = str(text)
    if "CE" in text_str:
        return "CE"
    elif "PE" in text_str:
        return "PE"
    return None

def render_parameter_mapper(df, inputs):
    """Render parameter mapping interface focused on pattern matching"""
    if df is not None:
        st.markdown('<div class="subtitle">Step 2: Pattern-based Parameter Mapping</div>', unsafe_allow_html=True)
        st.markdown('<div class="card">', unsafe_allow_html=True)
        
        # Load resultset.xlsx if available
        resultset_path = os.path.join(IMPORT_DIR, RESULTSET_FILE)
        resultset_df = None
        
        if os.path.exists(resultset_path):
            try:
                resultset_df = pd.read_excel(resultset_path)
                st.success(f"✅ {RESULTSET_FILE} loaded successfully")
                
                # Pattern configuration
                st.markdown("**Pattern Configuration:**")
                
                col1, col2 = st.columns(2)
                with col1:
                    pattern_column = st.selectbox(
                        "Pattern Column",
                        options=resultset_df.columns,
                        help="Select column containing pattern values (e.g., Name)",
                        key="pattern_column_select"
                    )
                
                with col2:
                    # Show sample values for reference
                    if pattern_column:
                        sample_values = resultset_df[pattern_column].dropna().head(5).tolist()
                        st.write("Sample values:")
                        for val in sample_values:
                            st.write(f"`{val}`")
                
                # Range configuration
                st.markdown("**Numeric Range Filter:**")
                range_col1, range_col2, range_col3 = st.columns(3)
                
                with range_col1:
                    min_value = st.number_input("Min Value", value=1000, step=100, key="min_value_input")
                
                with range_col2:
                    max_value = st.number_input("Max Value", value=2000, step=100, key="max_value_input")
                
                with range_col3:
                    st.write("")
                    include_ce = st.checkbox("Include CE", value=True, key="include_ce_check")
                    include_pe = st.checkbox("Include PE", value=True, key="include_pe_check")
                
                # Target PF parameter
                target_param = st.selectbox(
                    "Target PF Parameter",
                    options=df.columns,
                    help="Select which PF parameter to populate with pattern values",
                    key="target_param_select"
                )
                
                # Constant prefix (optional)
                constant_prefix = st.text_input(
                    "Constant Prefix (optional)",
                    help="Fixed value to prepend to each pattern (e.g., SBIN25SEPFUT|)",
                    key="constant_prefix_input"
                )
                
                # Generate pattern-based data
                if st.button("🔍 Find Matching Patterns", key="generate_pattern_button", use_container_width=True):
                    if pattern_column and target_param:
                        # Extract relevant rows based on pattern
                        pattern_values = []
                        
                        for value in resultset_df[pattern_column]:
                            if pd.isna(value):
                                continue
                                
                            value_str = str(value)
                            
                            # Extract numeric value and option type
                            numeric_val = extract_numeric_value(value_str)
                            option_type = extract_option_type(value_str)
                            
                            # Check if this value matches our criteria
                            matches_criteria = True
                            
                            # Check numeric range
                            if numeric_val is None:
                                matches_criteria = False
                            elif not (min_value <= numeric_val <= max_value):
                                matches_criteria = False
                            
                            # Check option type
                            if option_type is None:
                                matches_criteria = False
                            elif (option_type == "CE" and not include_ce) or (option_type == "PE" and not include_pe):
                                matches_criteria = False
                            
                            if matches_criteria:
                                if constant_prefix:
                                    # Remove any trailing | if present and add properly
                                    prefix = constant_prefix.rstrip('|')
                                    pattern_values.append(f"{prefix}|{value_str}")
                                else:
                                    pattern_values.append(value_str)
                        
                        if pattern_values:
                            # Remove duplicates while preserving order
                            pattern_values = list(dict.fromkeys(pattern_values))
                            
                            # Store pattern data for later use
                            inputs[f"{target_param}_pattern"] = {
                                "type": "pattern",
                                "pattern_column": pattern_column,
                                "min_value": min_value,
                                "max_value": max_value,
                                "include_ce": include_ce,
                                "include_pe": include_pe,
                                "constant_prefix": constant_prefix,
                                "pattern_values": pattern_values
                            }
                            
                            # Clear any existing simple mapping for this parameter
                            mapped_key = f"{target_param}_mapped"
                            if mapped_key in inputs:
                                del inputs[mapped_key]
                            
                            # Also clear the direct input value
                            if target_param in inputs:
                                del inputs[target_param]
                            
                            # Show preview
                            st.success(f"✅ Found {len(pattern_values)} distinct matching patterns!")
                            
                            # Show pattern preview
                            st.markdown("**Pattern Preview:**")
                            preview_cols = st.columns(2)
                            for i, pattern in enumerate(pattern_values[:10]):
                                col_idx = i % 2
                                with preview_cols[col_idx]:
                                    st.info(f"`{pattern}`")
                            
                            if len(pattern_values) > 10:
                                st.info(f"... and {len(pattern_values) - 10} more patterns")
                            
                            # Show what the final output will look like
                            st.markdown("**Final Output Preview:**")
                            st.info(f"The generated Excel will contain {len(pattern_values)} rows with distinct pattern values in the '{target_param}' column.")
                            
                        else:
                            st.warning("⚠️ No patterns found matching criteria")
                    else:
                        st.warning("⚠️ Please select pattern column and target parameter")
                
                # Show current pattern status
                pattern_key = f"{target_param}_pattern"
                if pattern_key in inputs:
                    pattern_data = inputs[pattern_key]
                    st.markdown("**Current Pattern Status:**")
                    st.success(f"✅ Ready to generate {len(pattern_data['pattern_values'])} distinct rows with pattern values in '{target_param}'")
                
                # Debug: Show what's in inputs
                with st.expander("Debug: Inputs Content", expanded=False):
                    st.write("Current inputs keys:", list(inputs.keys()))
                    for key, value in inputs.items():
                        if key.endswith('_pattern'):
                            st.write(f"{key}: {len(value['pattern_values'])} pattern values")
                            st.write("First few values:", value['pattern_values'][:3])
                        else:
                            st.write(f"{key}: {value}")
            
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
                import traceback
                st.code(traceback.format_exc())
        
        else:
            st.warning(f"⚠️ {RESULTSET_FILE} not found")
            st.info(f"Looking for file at: {resultset_path}")
            st.info("Files in directory:")
            try:
                files = os.listdir(IMPORT_DIR)
                for file in files:
                    st.write(f"- {file}")
            except Exception as e:
                st.error(f"Could not list directory contents: {e}")
        
        st.markdown('</div>', unsafe_allow_html=True)
    
    return inputs