import streamlit as st
import pandas as pd
import os
from utils.file_handling import get_next_filename

def render_generator(inputs, save_name):
    """Render file generation interface focused on pattern output"""
    if inputs:
        st.markdown('<div class="subtitle">Step 3: Generate Output File</div>', unsafe_allow_html=True)
        st.markdown('<div class="card">', unsafe_allow_html=True)
        
        # Check if we have pattern-based data
        pattern_params = [k for k in inputs.keys() if k.endswith('_pattern')]
        
        if pattern_params:
            # Get pattern data
            pattern_data = inputs[pattern_params[0]]
            pattern_rows = len(pattern_data['pattern_values'])
            target_param = pattern_params[0].replace('_pattern', '')
            
            st.info(f"🎯 Pattern-based data detected: {pattern_rows} distinct rows ready for generation")
            
            # Show final preview
            st.markdown("**Final Output Preview:**")
            
            # Create a preview DataFrame
            preview_data = {}
            
            # Add pattern values
            preview_data[target_param] = pattern_data['pattern_values'][:5]  # First 5 for preview
            
            # Add other columns with sample values
            for key, value in inputs.items():
                if not key.endswith(('_pattern', '_mapped')) and key != target_param:
                    preview_data[key] = [value] * min(5, pattern_rows)
            
            preview_df = pd.DataFrame(preview_data)
            st.dataframe(preview_df, use_container_width=True)
            
            if pattern_rows > 5:
                st.info(f"Preview shows first 5 of {pattern_rows} total rows")
            
            # Generate pattern-based data
            if st.button("📥 Generate Excel File", use_container_width=True, key="generate_pattern_excel"):
                try:
                    # Create DataFrame with pattern data
                    new_data = {}
                    
                    # Add pattern values
                    new_data[target_param] = pattern_data['pattern_values']
                    
                    # Add other column values (repeat for all pattern rows)
                    for key, value in inputs.items():
                        if not key.endswith(('_pattern', '_mapped')) and key != target_param:
                            new_data[key] = [value] * pattern_rows
                    
                    # Create the final DataFrame
                    new_df = pd.DataFrame(new_data)
                    
                    base_name = save_name if save_name else "PF_Pattern_Output"
                    output_file = get_next_filename(base_name)
                    
                    # Save to Excel
                    new_df.to_excel(output_file, index=False)
                    
                    # Verify file was created
                    if os.path.exists(output_file):
                        st.success(f"✅ Successfully generated {pattern_rows} distinct pattern rows: {output_file}")
                        
                        # Show full preview of generated data
                        with st.expander("View Full Generated Data", expanded=False):
                            st.dataframe(new_df, use_container_width=True)
                        
                        # Download button - This is the key fix
                        with open(output_file, "rb") as f:
                            file_data = f.read()
                            
                        st.download_button(
                            label="⬇️ Download Excel File",
                            data=file_data,
                            file_name=output_file,
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True,
                            key="download_excel_button"
                        )
                        
                        # Also show the file path for manual access
                        st.info(f"File saved at: {os.path.abspath(output_file)}")
                    else:
                        st.error(f"❌ Failed to create file: {output_file}")
                        
                except Exception as e:
                    st.error(f"❌ Error generating Excel file: {str(e)}")
                    import traceback
                    st.code(traceback.format_exc())
        
        else:
            st.warning("No pattern data found. Please configure pattern matching first.")
            
            # Debug: Show what inputs are available
            with st.expander("Debug: Available Inputs"):
                st.write("Keys in inputs:", list(inputs.keys()))
                for key, value in inputs.items():
                    if hasattr(value, '__len__') and not isinstance(value, str):
                        st.write(f"{key}: {type(value)} - length {len(value)}")
                    else:
                        st.write(f"{key}: {type(value)} - {value}")
        
        st.markdown('</div>', unsafe_allow_html=True)