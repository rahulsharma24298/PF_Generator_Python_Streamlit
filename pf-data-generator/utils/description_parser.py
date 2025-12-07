import re
import pandas as pd
import random

def extract_numeric_value(text):
    """Extract numeric value from text for sorting and comparison"""
    numbers = re.findall(r'\d+', str(text))
    return int(numbers[0]) if numbers else 0

def filter_by_pattern_and_range(results_df, pattern, min_val=None, max_val=None, option_type=None):
    """Filter results based on pattern, range, and option type"""
    filtered_df = results_df.copy()
    
    # Filter by option type (CE/PE) if specified
    if option_type:
        filtered_df = filtered_df[filtered_df['OptionType'] == option_type]
    
    # Extract numeric values for comparison
    filtered_df['numeric_value'] = filtered_df['Name'].apply(extract_numeric_value)
    
    # Apply range filters if specified
    if min_val is not None:
        filtered_df = filtered_df[filtered_df['numeric_value'] >= min_val]
    if max_val is not None:
        filtered_df = filtered_df[filtered_df['numeric_value'] <= max_val]
    
    return filtered_df

def generate_description_pattern(part1_pattern, part1_value, part1_filters, 
                                part2_pattern, part2_value, part2_filters, 
                                separator="|"):
    """Generate description pattern based on configuration"""
    pattern_data = {
        'part1': {
            'pattern': part1_pattern,
            'value': part1_value,
            'filters': part1_filters
        },
        'part2': {
            'pattern': part2_pattern,
            'value': part2_value,
            'filters': part2_filters
        },
        'separator': separator
    }
    
    return str(pattern_data)

def parse_description_pattern(pattern_str):
    """Parse description pattern from string"""
    try:
        # Simple parsing for the pattern string
        if pattern_str.startswith("{") and "part1" in pattern_str:
            return eval(pattern_str)
        else:
            # Legacy format (simple string)
            return {
                'part1': {'pattern': 'constant', 'value': pattern_str.split('|')[0] if '|' in pattern_str else pattern_str},
                'part2': {'pattern': 'constant', 'value': pattern_str.split('|')[1] if '|' in pattern_str else pattern_str},
                'separator': '|'
            }
    except:
        # Fallback for any parsing errors
        return {
            'part1': {'pattern': 'constant', 'value': pattern_str},
            'part2': {'pattern': 'constant', 'value': pattern_str},
            'separator': '|'
        }

def apply_description_pattern(description_pattern, results_df, row_count):
    """Apply description pattern to generate actual values"""
    if not isinstance(description_pattern, dict):
        pattern_data = parse_description_pattern(description_pattern)
    else:
        pattern_data = description_pattern
    
    descriptions = []
    
    for i in range(row_count):
        part1 = generate_part(pattern_data['part1'], results_df, i)
        part2 = generate_part(pattern_data['part2'], results_df, i)
        
        descriptions.append(f"{part1}{pattern_data['separator']}{part2}")
    
    return descriptions

def generate_part(part_config, results_df, index):
    """Generate a single part of the description"""
    if part_config['pattern'] == 'constant':
        return part_config['value']
    else:  # from resultset
        filtered_df = filter_by_pattern_and_range(
            results_df, 
            part_config['value'],
            part_config['filters'].get('min_val'),
            part_config['filters'].get('max_val'),
            part_config['filters'].get('option_type')
        )
        
        if not filtered_df.empty:
            # Use modulo to cycle through available options
            selected_index = index % len(filtered_df)
            return filtered_df['Name'].iloc[selected_index]
        else:
            return part_config['value']  # Fallback to the pattern value