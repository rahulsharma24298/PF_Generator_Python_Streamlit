import streamlit as st
import pandas as pd
from utils.description_parser import filter_by_pattern_and_range, generate_description_pattern

def render_description_builder(results_df):
    """Render the description builder interface"""
    if results_df is None or results_df.empty:
        return "constant", "", {}, "constant", "", {}
    
    st.markdown("**Description Builder**")
    st.info("Configure how to build the Description field using values from the resultset.csv file")
    
    # Part 1 configuration
    col1, col2, col3 = st.columns([2, 2, 2])
    
    with col1:
        st.markdown("**First Part**")
        part1_pattern = st.radio(
            "Source for first part:",
            ["constant", "from resultset"],
            key="part1_source",
            horizontal=True
        )
    
    with col2:
        if part1_pattern == "constant":
            part1_value = st.text_input("Constant value:", "SBIN25SEP1060CE", key="part1_constant")
        else:
            available_names = results_df['Name'].unique()
            part1_value = st.selectbox("Select Name:", available_names, key="part1_name")
    
    with col3:
        part1_filters = {}
        if part1_pattern == "from resultset":
            st.markdown("**Filters**")
            option_type1 = st.selectbox(
                "Option Type:",
                ["Any", "CE", "PE"],
                key="part1_option_type"
            )
            part1_filters['option_type'] = option_type1 if option_type1 != "Any" else None
            
            min_val1 = st.number_input("Min Value:", min_value=0, value=1000, key="part1_min")
            max_val1 = st.number_input("Max Value:", min_value=0, value=1100, key="part1_max")
            part1_filters['min_val'] = min_val1
            part1_filters['max_val'] = max_val1
    
    # Part 2 configuration
    col4, col5, col6 = st.columns([2, 2, 2])
    
    with col4:
        st.markdown("**Second Part**")
        part2_pattern = st.radio(
            "Source for second part:",
            ["constant", "from resultset"],
            key="part2_source",
            horizontal=True
        )
    
    with col5:
        if part2_pattern == "constant":
            part2_value = st.text_input("Constant value:", "SBIN25SEP1060CE", key="part2_constant")
        else:
            available_names = results_df['Name'].unique()
            part2_value = st.selectbox("Select Name:", available_names, key="part2_name")
    
    with col6:
        part2_filters = {}
        if part2_pattern == "from resultset":
            st.markdown("**Filters**")
            option_type2 = st.selectbox(
                "Option Type:",
                ["Any", "CE", "PE"],
                key="part2_option_type"
            )
            part2_filters['option_type'] = option_type2 if option_type2 != "Any" else None
            
            min_val2 = st.number_input("Min Value:", min_value=0, value=1000, key="part2_min")
            max_val2 = st.number_input("Max Value:", min_value=0, value=1100, key="part2_max")
            part2_filters['min_val'] = min_val2
            part2_filters['max_val'] = max_val2
    
    # Separator configuration
    separator = st.text_input("Separator:", "|", key="separator")
    
    # Generate description pattern
    description_pattern = generate_description_pattern(
        part1_pattern, part1_value, part1_filters,
        part2_pattern, part2_value, part2_filters,
        separator
    )
    
    # Show preview of filtered results
    if part1_pattern == "from resultset" or part2_pattern == "from resultset":
        with st.expander("Preview Filtered Results", expanded=False):
            if part1_pattern == "from resultset":
                filtered1 = filter_by_pattern_and_range(
                    results_df, part1_value, part1_filters.get('min_val'), 
                    part1_filters.get('max_val'), part1_filters.get('option_type')
                )
                st.write(f"First part matches: {len(filtered1)} records")
                st.dataframe(filtered1[['Name', 'OptionType', 'StrikePrice']].head())
            
            if part2_pattern == "from resultset":
                filtered2 = filter_by_pattern_and_range(
                    results_df, part2_value, part2_filters.get('min_val'), 
                    part2_filters.get('max_val'), part2_filters.get('option_type')
                )
                st.write(f"Second part matches: {len(filtered2)} records")
                st.dataframe(filtered2[['Name', 'OptionType', 'StrikePrice']].head())
    
    return description_pattern