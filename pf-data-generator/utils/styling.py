import streamlit as st

def apply_custom_styles():
    """Apply custom CSS styles to the application with proper font contrast"""
    st.markdown("""
        <style>
            /* ===== BASE FONT SETTINGS ===== */
            * {
                font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif !important;
            }
            
            /* ===== GENERAL STYLES ===== */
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
            
            /* ===== CARD STYLES ===== */
            .card {
                padding: 20px;
                border-radius: 12px;
                background-color: #FFFFFF;
                box-shadow: 0 2px 8px rgba(0,0,0,0.1);
                margin-bottom: 20px;
                border: 1px solid #E0E0E0;
            }
            
            /* ===== TEXT STYLES ===== */
            .key-col {
                font-weight: bold;
                color: #1F618D;
                padding-top: 7px;
            }
            
            /* ===== STREAMLIT COMPONENT STYLES ===== */
            /* Main container */
            .main .block-container {
                padding-top: 2rem;
                padding-bottom: 2rem;
            }
            
            /* All text elements */
            .stApp, .stMarkdown, .stText, .stTitle, .stHeader {
                color: #333333 !important;
            }
            
            /* Radio buttons - fixed contrast */
            .stRadio > div {
                display: flex;
                flex-wrap: wrap;
                gap: 10px;
            }
            
            .stRadio > div > label {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 20px;
                padding: 8px 16px;
                transition: all 0.2s ease;
                color: #212529 !important;
            }
            
            .stRadio > div > label:hover {
                background-color: #e9ecef;
                border-color: #adb5bd;
            }
            
            .stRadio > div > label[data-testid="stRadioOption"] {
                color: #212529 !important;
            }
            
            .stRadio > div > label[data-testid="stRadioOption"] > div:first-child {
                margin-right: 8px;
                color: #212529 !important;
            }
            
            /* Selected radio button */
            .stRadio > div > [data-testid="stRadioOption"]:has(input:checked) {
                background-color: #2E86C1 !important;
                border-color: #2E86C1 !important;
                color: #FFFFFF !important;
            }
            
            .stRadio > div > [data-testid="stRadioOption"]:has(input:checked) > div {
                color: #FFFFFF !important;
            }
            
            /* Select boxes */
            .stSelectbox label {
                color: #333333 !important;
                font-weight: 600;
                margin-bottom: 5px;
            }
            
            .stSelectbox > div > div > select {
                color: #333333 !important;
                background-color: #FFFFFF;
                border: 1px solid #ced4da;
                border-radius: 6px;
            }
            
            /* Text inputs */
            .stTextInput label {
                color: #333333 !important;
                font-weight: 600;
                margin-bottom: 5px;
            }
            
            .stTextInput > div > div > input {
                color: #333333 !important;
                background-color: #FFFFFF;
                border: 1px solid #ced4da;
                border-radius: 6px;
            }
            
            /* Number inputs */
            .stNumberInput label {
                color: #333333 !important;
                font-weight: 600;
                margin-bottom: 5px;
            }
            
            .stNumberInput > div > div > input {
                color: #333333 !important;
                background-color: #FFFFFF;
                border: 1px solid #ced4da;
                border-radius: 6px;
            }
            
            /* Buttons */
            .stButton > button {
                color: #FFFFFF !important;
                background-color: #2E86C1;
                border: none;
                border-radius: 6px;
                font-weight: 600;
                transition: all 0.2s ease;
            }
            
            .stButton > button:hover {
                background-color: #1C6EA4;
                transform: translateY(-1px);
                box-shadow: 0 4px 8px rgba(0,0,0,0.1);
            }
            
            /* Checkboxes */
            .stCheckbox label {
                color: #333333 !important;
            }
            
            /* Metrics */
            [data-testid="stMetricLabel"] {
                color: #666666 !important;
                font-weight: 600;
            }
            
            [data-testid="stMetricValue"] {
                color: #2E86C1 !important;
                font-weight: bold;
            }
            
            /* Expanders */
            .streamlit-expanderHeader {
                color: #333333 !important;
                font-weight: 600;
                background-color: #f8f9fa;
                border-radius: 6px;
                padding: 10px 15px;
                border: 1px solid #E0E0E0;
            }
            
            .streamlit-expanderContent {
                color: #333333 !important;
                padding: 15px;
                background-color: #FFFFFF;
            }
            
            /* Data frames */
            .dataframe {
                color: #333333 !important;
                border-radius: 8px;
                overflow: hidden;
            }
            
            .dataframe thead th {
                background-color: #2E86C1;
                color: #FFFFFF !important;
            }
            
            .dataframe tbody td {
                color: #333333 !important;
                background-color: #FFFFFF;
            }
            
            /* Info, warning, success boxes */
            .stAlert {
                color: #333333 !important;
            }
            
            .stInfo {
                background-color: #D6EAF8 !important;
                color: #0c5460 !important;
                border-left: 5px solid #2E86C1;
            }
            
            .stSuccess {
                background-color: #D5F5E3 !important;
                color: #155724 !important;
                border-left: 5px solid #28a745;
            }
            
            .stWarning {
                background-color: #FDEBD0 !important;
                color: #856404 !important;
                border-left: 5px solid #ffc107;
            }
            
            .stError {
                background-color: #F8D7DA !important;
                color: #721c24 !important;
                border-left: 5px solid #dc3545;
            }
            
            /* ===== CUSTOM COMPONENT STYLES ===== */
            /* Key-value pairs */
            .kv-pair {
                display: flex;
                align-items: center;
                margin-bottom: 10px;
                padding: 8px;
                background-color: #f8f9fa;
                border-radius: 6px;
                border: 1px solid #e9ecef;
                transition: all 0.2s ease;
                color: #333333 !important;
            }
            
            .kv-pair:hover {
                background-color: #e9ecef;
                box-shadow: 0 2px 4px rgba(0,0,0,0.05);
            }
            
            .kv-key {
                font-weight: bold;
                min-width: 120px;
                color: #1F618D;
                padding-right: 10px;
            }
            
            .kv-value {
                flex-grow: 1;
                color: #333333 !important;
            }
            
            /* Mapped fields */
            .mapped-field {
                background-color: #e8f5e9;
                border-left: 4px solid #4caf50;
                color: #333333 !important;
            }
            
            .mapped-indicator {
                font-size: 12px;
                color: #4caf50;
                font-weight: bold;
                margin-left: 5px;
            }
            
            /* Mapping containers */
            .mapping-container {
                background-color: #f0f8ff;
                border-radius: 8px;
                padding: 15px;
                margin-bottom: 15px;
                border: 1px solid #b3d9ff;
                color: #333333 !important;
            }
            
            .mapping-header {
                font-weight: bold;
                color: #0066cc;
                margin-bottom: 10px;
                display: flex;
                align-items: center;
            }
            
            .mapping-header:before {
                content: "🔗";
                margin-right: 8px;
            }
            
            .mapping-row {
                display: flex;
                align-items: center;
                margin-bottom: 10px;
                padding: 10px;
                background-color: #f0f8ff;
                border-radius: 8px;
                border: 1px solid #b3d9ff;
                color: #333333 !important;
            }
            
            /* ===== RESPONSIVE DESIGN ===== */
            @media (max-width: 768px) {
                .kv-pair {
                    flex-direction: column;
                    align-items: flex-start;
                }
                
                .kv-key {
                    min-width: unset;
                    margin-bottom: 5px;
                }
                
                .mapping-row {
                    flex-direction: column;
                    align-items: flex-start;
                }
                
                .stRadio > div {
                    flex-direction: column;
                    gap: 5px;
                }
            }
            
            /* ===== SCROLLBAR STYLES ===== */
            ::-webkit-scrollbar {
                width: 8px;
                height: 8px;
            }
            
            ::-webkit-scrollbar-track {
                background: #f1f1f1;
                border-radius: 10px;
            }
            
            ::-webkit-scrollbar-thumb {
                background: #c1c1c1;
                border-radius: 10px;
            }
            
            ::-webkit-scrollbar-thumb:hover {
                background: #a8a8a8;
            }
            
            /* ===== DARK MODE COMPATIBILITY ===== */
            @media (prefers-color-scheme: dark) {
                .card {
                    background-color: #2d3748;
                    border-color: #4a5568;
                }
                
                .kv-pair {
                    background-color: #2d3748;
                    border-color: #4a5568;
                    color: #e2e8f0 !important;
                }
                
                .kv-key {
                    color: #63b3ed;
                }
                
                .stRadio > div > label {
                    background-color: #2d3748;
                    border-color: #4a5568;
                    color: #e2e8f0 !important;
                }
            }
        </style>
    """, unsafe_allow_html=True)
    
    # JavaScript for additional styling enhancements
    st.markdown("""
        <script>
            document.addEventListener('DOMContentLoaded', function() {
                // Ensure all text has proper contrast
                function ensureTextContrast() {
                    // Set all text to dark color for better readability
                    const allTextElements = document.querySelectorAll('*');
                    allTextElements.forEach(el => {
                        if (window.getComputedStyle(el).color.includes('255, 255, 255') || 
                            window.getComputedStyle(el).color === 'rgb(255, 255, 255)') {
                            el.style.color = '#333333 !important';
                        }
                        
                        // Fix Streamlit specific elements
                        const computedStyle = window.getComputedStyle(el);
                        const bgColor = computedStyle.backgroundColor;
                        const textColor = computedStyle.color;
                        
                        // If background is light, ensure text is dark
                        if (bgColor.includes('255, 255, 255') || bgColor === 'rgb(255, 255, 255)' ||
                            bgColor.includes('248, 249, 250') || bgColor === 'rgb(248, 249, 250)') {
                            if (textColor.includes('255, 255, 255') || textColor === 'rgb(255, 255, 255)') {
                                el.style.color = '#333333 !important';
                            }
                        }
                    });
                    
                    // Specifically target Streamlit radio buttons
                    const radioLabels = document.querySelectorAll('.stRadio label, .stRadio div');
                    radioLabels.forEach(label => {
                        label.style.color = '#333333 !important';
                    });
                    
                    // Fix select box text
                    const selectBoxes = document.querySelectorAll('.stSelectbox, .stSelectbox label, .stSelectbox div');
                    selectBoxes.forEach(el => {
                        el.style.color = '#333333 !important';
                    });
                }
                
                // Run initially and after a delay to catch dynamically loaded content
                ensureTextContrast();
                setTimeout(ensureTextContrast, 1000);
                setTimeout(ensureTextContrast, 3000);
                
                // Also run when content changes
                const observer = new MutationObserver(ensureTextContrast);
                observer.observe(document.body, { childList: true, subtree: true });
            });
        </script>
    """, unsafe_allow_html=True)