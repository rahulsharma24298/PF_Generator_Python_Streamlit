import os
from collections import Counter

base_path = r"C:\Users\rahul\OneDrive\Desktop\INFRA\logs\LOG_OUTPUTS"

case1_data = []
case5_data = []

# Read data
for folder_name in os.listdir(base_path):
    folder_path = os.path.join(base_path, folder_name)
    if os.path.isdir(folder_path) and (folder_name.endswith("Case1") or folder_name.endswith("Case5")):
        file_path = os.path.join(folder_path, "Combination_Summary.txt")
        if os.path.isfile(file_path):
            with open(file_path, "r") as f:
                lines = f.readlines()
                if len(lines) > 1:
                    # Extract first data line (line after header)
                    first_data_line = lines[1].strip()
                    parts = [p.strip() for p in first_data_line.split("|")]
                    if len(parts) == 3:
                        combination, filled_count, cancelled = parts
                        if folder_name.endswith("Case1"):
                            case1_data.append((folder_name, combination, filled_count, cancelled))
                        else:  # Case5
                            case5_data.append((folder_name, combination, filled_count, cancelled))

# Find most used combinations
def most_used_combination(data):
    comb_counter = Counter(row[1] for row in data)
    if comb_counter:
        return comb_counter.most_common(1)[0][0]
    return None

most_used_case1 = most_used_combination(case1_data)
most_used_case5 = most_used_combination(case5_data)

# Prepare output
with open(os.path.join(base_path, "best_prediction.txt"), "w") as out_file:
    # Case1 entries
    out_file.write("Folder Name         | Combination  | Filled Count | Cancelled \n")
    for row in case1_data:
        out_file.write(f"{row[0]}| {row[1]:<12}| {row[2]:>11} | {row[3]:>9}\n")
    out_file.write("\nMost used Case is \n\n")
    out_file.write("Folder Name         | Combination  |\n")
    if case1_data:
        out_file.write(f"{case1_data[0][0]}| {most_used_case1:<12}|\n")
    else:
        out_file.write("No Case1 data found\n")

    out_file.write("\n\n")

    # Case5 entries
    out_file.write("Folder Name         | Combination  | Filled Count | Cancelled \n")
    for row in case5_data:
        out_file.write(f"{row[0]}| {row[1]:<12}| {row[2]:>11} | {row[3]:>9}\n")
    out_file.write("\nMost used Case is \n\n")
    out_file.write("Folder Name         | Combination  |\n")
    if case5_data:
        out_file.write(f"{case5_data[0][0]}| {most_used_case5:<12}|\n")
    else:
        out_file.write("No Case5 data found\n")

print("best_prediction.txt created successfully.")
