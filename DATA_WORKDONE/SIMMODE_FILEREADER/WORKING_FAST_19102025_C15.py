import os
import re
import gc

# ==== Configurable PARAMS ====
IN_OUT_RRANGE = 300
EXPM = 4

MARGN_INC_start = 6
MARGN_INC_end = 6

USPD1_start = 10
USPD1_end = 12

USPD5_start = 10
USPD5_end = 12
stt = 0.000125
BLQ = 75
EXPCost_S = 14195
EXPCost_B = 4495

input_dir = r'C:\Users\rahul\OneDrive\Desktop\INFRA\logs\Sample_logs\archive\logs'
output_base_dir = r'C:\Users\rahul\OneDrive\Desktop\INFRA\logs\Sample_logs\archive\logs\LOG_OUTPUTS'

re_strike_dte = re.compile(r'Strike1\s*(\d+)\s*Strike2\s*(\d+).*?dte\s*([\d.]+)')
re_LTP = re.compile(r'LTP\s*([\d.]+)')
re_token = re.compile(r'Token:\s*(\d+)\s+BID\s+([\d-]+),\s+ASK\s+([\d-]+)')

def select_case_and_extract(filename):
    case_type = None
    strike1 = strike2 = dte = None
    with open(filename, 'r', encoding='utf-8') as f:
        for line in f:
            if "OPCL param.second OPEN" in line:
                case_type = 1
            elif "OPCL param.second CLOSE" in line:
                case_type = 5
            if strike1 is None or strike2 is None or dte is None:
                m = re_strike_dte.search(line)
                if m:
                    strike1 = float(m.group(1)) / 100
                    strike2 = float(m.group(2)) / 100
                    dte = float(m.group(3))
            if case_type is not None and strike1 is not None and strike2 is not None and dte is not None:
                break
    return case_type, strike1, strike2, dte

def parse_file_once(filename):
    LTP_records = []
    spread_indices = []
    with open(filename, 'r', encoding='utf-8') as f:
        for i, line in enumerate(f):
            m_ltp = re_LTP.search(line)
            if m_ltp:
                LTP_records.append((i, float(m_ltp.group(1)) / 100))
            if "calculateSpread called with mkt_prices:" in line:
                spread_indices.append(i)
    return LTP_records, spread_indices

def get_latest_LTP(line_no, LTP_records):
    for ln, ltp in reversed(LTP_records):
        if ln < line_no:
            return ltp
    return None

def process_single_log(filename):
    case, strike1, strike2, dte = select_case_and_extract(filename)
    if case not in (1, 5):
        print(f"Skipping file {os.path.basename(filename)} - Unrecognized case: {case}")
        return
    if None in (strike1, strike2, dte):
        print(f"Skipping file {os.path.basename(filename)} - Missing strike or dte data")
        return
    LTP_records, spread_indices = parse_file_once(filename)
    cash = abs(strike1 - strike2)
    basename = os.path.splitext(os.path.basename(filename))[0]
    output_dir = os.path.join(output_base_dir, f"{basename}_Case{case}")
    os.makedirs(output_dir, exist_ok=True)
    comb_stats = {}
    with open(filename, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    uspd_range = range(USPD1_start, USPD1_end + 1) if case == 1 else range(USPD5_start, USPD5_end + 1)
    margn_range = range(MARGN_INC_start, MARGN_INC_end + 1)
    for idx in spread_indices:
        tokens = []
        for j in range(idx + 1, min(idx + 12, len(lines))):
            m = re_token.search(lines[j])
            if m:
                tokens.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
            if len(tokens) >= 4:
                break
        if len(tokens) < 4:
            continue
        LTP = get_latest_LTP(idx, LTP_records)
        if LTP is None:
            continue
        for m in margn_range:
            for u in uspd_range:
                bid = [t[1] / 100 for t in tokens[:4]]
                ask = [t[2] / 100 for t in tokens[:4]]
                diff = abs(strike1 - strike2)
                if case == 1:
                    val = abs((bid[1] + bid[3]) - (ask[0] + ask[2]))
                    mkt_spread = diff - val
                else:
                    val = abs((bid[0] + bid[2]) - (ask[1] + ask[3]))
                    mkt_spread = val - diff
                if case == 1:
                    prices = [
                        (tokens[0][2], EXPCost_B),
                        (tokens[1][1], EXPCost_S),
                        (tokens[2][2], EXPCost_B),
                        (tokens[3][1], EXPCost_S)
                    ]
                else:
                    prices = [
                        (tokens[0][1], EXPCost_S),
                        (tokens[1][2], EXPCost_B),
                        (tokens[2][1], EXPCost_S),
                        (tokens[3][2], EXPCost_B)
                    ]
                expense_price = sum([(p / 100 * cost) / 10000000 for p, cost in prices])
                currentcashInterest = (cash * ((u / 100) / 365) * dte)
                noncashInterest = (LTP * 2 * (EXPM / 100) * ((m / 100) / 365) * dte)
                fairPrice = expense_price + currentcashInterest + noncashInterest + (stt * cash if case == 1 else 0)
                key = f"M{m}_U{u}"
                comb_stats.setdefault(key, [0, 0])
                if mkt_spread > fairPrice:
                    comb_stats[key][0] += 1
                else:
                    comb_stats[key][1] += 1
    if comb_stats:
        summary_path = os.path.join(output_dir, "Combination_Summary.txt")
        with open(summary_path, "w", encoding="utf-8") as sf:
            sf.write("Combination | Filled Count | Cancelled\n")
            sorted_combs = sorted(comb_stats.items(), key=lambda x: x[1][0], reverse=True)
            for comb, counts in sorted_combs:
                sf.write(f"{comb:12} | {counts[0]:12} | {counts[1]:9}\n")
        print(f"Processed {basename} (Case {case}) successfully.")
    else:
        print(f"No valid data found for {basename} (Case {case})")

def process_batch(files):
    for f in files:
        process_single_log(f)
    gc.collect()

def main():
    files = sorted(
        [os.path.join(input_dir, f) for f in os.listdir(input_dir) if f.lower().endswith('.log')]
    )
    total_files = len(files)
    processed = 0

    while processed < total_files:
        n = None
        # Only ask for files number when n is None (first or after batch)
        while n is None:
            try:
                n_input = input(f"\nEnter number of files to process (remaining {total_files - processed}): ").strip()
                n = int(n_input)
                if n <= 0:
                    print("Please enter a positive number.")
                    n = None
            except ValueError:
                print("Invalid input. Please enter a valid number.")
                n = None

        next_batch = files[processed:processed + n]
        if not next_batch:
            print("No more files to process.")
            break

        print(f"Processing files {processed + 1} to {processed + len(next_batch)} of {total_files}...")
        process_batch(next_batch)
        processed += len(next_batch)

        if processed >= total_files:
            print("All files processed.")
            break

        # After processing batch, ask if user wants to continue
        while True:
            cont = input("Process more files? (number of files to process further/no): ").strip().lower()
            if cont == "no":
                print("Terminating program as requested.")
                return
            elif cont.isdigit():
                n = int(cont)
                if n <= 0:
                    print("Please enter a positive number.")
                    continue
                break  # n is set for next batch, break inner loop to outer while continue
            else:
                print("Invalid response. Please enter a number or 'no'.")

if __name__ == "__main__":
    main()
