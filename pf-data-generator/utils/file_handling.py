import os
import json
import pandas as pd
from config import STRUCTURE_FILE

def load_structures():
    """Load saved structures from file"""
    if os.path.exists(STRUCTURE_FILE):
        with open(STRUCTURE_FILE, "r") as f:
            return json.load(f)
    return {}

def save_structures(structures):
    """Save structures to file"""
    with open(STRUCTURE_FILE, "w") as f:
        json.dump(structures, f, indent=4)

def get_next_filename(base_name):
    """Generate a sequential filename"""
    i = 1
    while os.path.exists(f"{base_name}_{i}.xlsx"):
        i += 1
    return f"{base_name}_{i}.xlsx"