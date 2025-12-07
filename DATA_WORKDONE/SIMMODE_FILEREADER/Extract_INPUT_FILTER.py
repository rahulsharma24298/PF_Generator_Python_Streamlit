import os
import re
from pathlib import Path

# Define main log folder
log_folder = Path(r"C:\Users\rahul\OneDrive\Desktop\INFRA\logs\logs")

# Define output folder
filtered_folder = log_folder / "Filtered"
filtered_folder.mkdir(parents=True, exist_ok=True)

# Common signed number regex (positive or negative, integer or decimal)
num_pattern = r"-?\d+(?:\.\d+)?"

# Define regex patterns for identifying target log lines
patterns = [
    re.compile(
        r"PF\[\d+\]\s+IsOpenBox\s+set\s+to\s+(true|false)\s+param\.first\s+OPCL\s+param\.second\s+(OPEN|CLOSE)",
        re.IGNORECASE
    ),
    re.compile(
        r"ATM\s+strike\s+\d+\s+is\s+outside\s+tradable\s+range\s+of\s+LTP\s+\d+\s+MinRange\s+\d+\s+MaxRange\s+\d+",
        re.IGNORECASE
    ),
    re.compile(
        fr"Case\s+1\s*:\s*FairPrice\s+{num_pattern}\s+Expense_price\s+{num_pattern}\s+currentcashInterest\s+{num_pattern}\s+noncashInterest\s+{num_pattern}\s+stt\s+{num_pattern}\s+Strike1\s+-?\d+\s+Strike2\s+-?\d+\s+Expense_cost_sum\s+{num_pattern}\s+Cash\s+{num_pattern}\s+dte\s+{num_pattern}",
        re.IGNORECASE
    ),
    re.compile(
        fr"Case\s+5\s*:\s*FairPrice\s+{num_pattern}\s+Expense_price\s+{num_pattern}\s+currentcashInterest\s+{num_pattern}\s+noncashInterest\s+{num_pattern}\s+Strike1\s+-?\d+\s+Strike2\s+-?\d+\s+Expense_cost_sum\s+{num_pattern}\s+Cash\s+{num_pattern}\s+dte\s+{num_pattern}",
        re.IGNORECASE
    ),
    re.compile(
        r"PF\[\d+\]\s+calculateSpread\s+called\s+with\s+mkt_prices:",
        re.IGNORECASE
    ),
]

# Iterate through .log files in folder
for log_file in log_folder.glob("*.log"):
    filtered_lines = []
    with open(log_file, "r", encoding="utf-8", errors="ignore") as f:
        lines = f.readlines()
        i = 0
        while i < len(lines):
            line = lines[i]
            if any(p.search(line) for p in patterns):
                if "calculateSpread called" in line:
                    # Capture the next few lines if they contain Token data
                    spread_block = [line]
                    j = i + 1
                    while j < len(lines) and re.search(r"Token:\d+", lines[j]):
                        spread_block.append(lines[j])
                        j += 1
                    filtered_lines.extend(spread_block)
                    i = j
                else:
                    filtered_lines.append(line)
                    i += 1
            else:
                i += 1

    # Write filtered output
    if filtered_lines:
        output_file = filtered_folder / f"{log_file.stem}_Filtered.log"
        with open(output_file, "w", encoding="utf-8") as out:
            out.writelines(filtered_lines)

print(f"✅ All filtered files created in: {filtered_folder}")
