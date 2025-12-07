import os
import re
import gc

# ==== Configurable PARAMS ====
IN_OUT_RRANGE = 500
EXPM = 2

MARGN_INC_start = 6
MARGN_INC_end = 6

USPD1_start = 12
USPD1_end = 14

USPD5_start = 12
USPD5_end = 14
stt = 0.000125
BLQ = 75
EXPCost_S = 14195
EXPCost_B = 4495

input_dir = r'C:\Users\rahul\OneDrive\Desktop\INFRA\logs\logs'
output_base_dir = r'C:\Users\rahul\OneDrive\Desktop\INFRA\logs\LOG_OUTPUTS'

# Logging control flags:
# 0 = no print, 1 = terminal only, 2 = file only, 3 = both
LOG_PRINT_MODE = 2             # For main calculations' output line
SPREAD_CHECK_PRINT_MODE = 2    # For spread check ("FILLED"/"Cancelled") line

def should_print_terminal(flag):
    return flag in (1, 3)

def should_write_file(flag):
    return flag in (2, 3)


def select_case(file_path):
    with open(file_path, 'r', encoding='utf-8') as f:
        for line in f:
            if "OPCL param.second" in line:
                if "OPEN" in line:
                    return 1
                elif "CLOSE" in line:
                    return 5
    return None


def parse_value_from_line(pattern, lines, current_idx):
    for i in range(current_idx, -1, -1):
        m = re.search(pattern, lines[i])
        if m:
            return float(m.group(1))
    return None


def extract_tokens_from_lines(lines, start_idx):
    tokens = []
    for i in range(start_idx + 1, len(lines)):
        token_line = lines[i].strip()
        if token_line.startswith(","):
            token_line = token_line.lstrip(",").strip()
        if token_line.startswith("Token:"):
            m = re.match(r'Token:(\d+)\s+BID\s+([\d-]+),\s+ASK\s+([\d-]+)', token_line)
            if m:
                tokens.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
            if len(tokens) >= 4:
                break
        else:
            break
    return tokens


def calculate_mkt_spread(case, Strike1, Strike2, tokens):
    tokens = tokens[:4]
    BID = [t[1] / 100 for t in tokens]
    ASK = [t[2] / 100 for t in tokens]
    cash_diff = abs(Strike1 - Strike2)
    if case == 1:
        val = abs((BID[1] + BID[3]) - (ASK[0] + ASK[2]))
        return cash_diff - val
    elif case == 5:
        val = abs((BID[0] + BID[2]) - (ASK[1] + ASK[3]))
        return val - cash_diff
    return None


def calculate_prices(case, LTP, Strike1, Strike2, Cash, dte, tokens, MARGN_INC, USPD):
    if case == 1 and len(tokens) >= 4:
        tokens = tokens[:4]
        prices = [
            (tokens[0][2], EXPCost_B),
            (tokens[1][1], EXPCost_S),
            (tokens[2][2], EXPCost_B),
            (tokens[3][1], EXPCost_S),
        ]
        Expense_price = sum([(p / 100 * cost) / 10000000 for p, cost in prices])
        currentcashInterest = (Cash * ((USPD / 100) / 365) * dte)
        noncashInterest = (LTP * 2 * (EXPM / 100) * ((MARGN_INC / 100) / 365) * dte)
        FairPrice = Expense_price + currentcashInterest + noncashInterest + stt * Cash
    elif case == 5 and len(tokens) >= 4:
        tokens = tokens[:4]
        prices = [
            (tokens[0][1], EXPCost_S),
            (tokens[1][2], EXPCost_B),
            (tokens[2][1], EXPCost_S),
            (tokens[3][2], EXPCost_B),
        ]
        Expense_price = sum([(p / 100 * cost) / 10000000 for p, cost in prices])
        currentcashInterest = (Cash * ((USPD / 100) / 365) * dte)
        noncashInterest = (LTP * 2 * (EXPM / 100) * ((MARGN_INC / 100) / 365) * dte)
        FairPrice = Expense_price + currentcashInterest + noncashInterest
    else:
        return None

    MKT_Spread = calculate_mkt_spread(case, Strike1, Strike2, tokens)
    return FairPrice, MKT_Spread, Expense_price, currentcashInterest, noncashInterest


def print_line(line, mode, file_handle=None):
    if should_print_terminal(mode):
        print(line, end='')
    if should_write_file(mode) and file_handle is not None:
        file_handle.write(line)


def process_single_log_file(file_path):
    case = select_case(file_path)
    if case not in [1, 5]:
        if should_print_terminal(LOG_PRINT_MODE) or should_print_terminal(SPREAD_CHECK_PRINT_MODE):
            print(f"Case not determined for {file_path}, skipping.\n")
        return

    with open(file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    base_name = os.path.splitext(os.path.basename(file_path))[0]
    output_dir = os.path.join(output_base_dir, f"{base_name}_Case{case}")
    if should_write_file(LOG_PRINT_MODE) or should_write_file(SPREAD_CHECK_PRINT_MODE):
        os.makedirs(output_dir, exist_ok=True)

    uspd_range = range(USPD1_start, USPD1_end + 1) if case == 1 else range(USPD5_start, USPD5_end + 1)
    margn_range = range(MARGN_INC_start, MARGN_INC_end + 1)

    for idx, line in enumerate(lines):
        if "calculateSpread called with mkt_prices:" in line:
            timestamp = line.split(": PF")[0].strip()
            tokens = extract_tokens_from_lines(lines, idx)
            LTP = parse_value_from_line(r'LTP\s+([\d.]+)', lines, idx)
            Strike1 = parse_value_from_line(r'Strike1\s+([\d.]+)', lines, idx)
            Strike2 = parse_value_from_line(r'Strike2\s+([\d.]+)', lines, idx)
            dte = parse_value_from_line(r'dte\s+([\d.]+)', lines, idx)
            if None in [LTP, Strike1, Strike2, dte] or len(tokens) < 4:
                if should_print_terminal(LOG_PRINT_MODE) or should_print_terminal(SPREAD_CHECK_PRINT_MODE):
                    print(f"Missing data/tokens at line {idx} in {file_path}, skipping packet.\n")
                continue
            LTP /= 100
            Strike1 /= 100
            Strike2 /= 100
            Cash = abs(Strike1 - Strike2)
            pf_no_match = re.search(r': (PF\[\d+\])', line)
            pf_no = pf_no_match.group(1) if pf_no_match else ''

            for m in margn_range:
                for u in uspd_range:
                    result = calculate_prices(case, LTP, Strike1, Strike2, Cash, dte, tokens, m, u)
                    if result:
                        FairPrice, MKT_Spread, Expense_price, currentcashInterest, noncashInterest = result
                        main_line = (
                            f"{timestamp} : {pf_no} Case {case} : FairPrice {FairPrice:.6f} "
                            f"MKT_Spread {MKT_Spread:.6f} Expense_price {Expense_price:.6f} "
                            f"currentcashInterest {currentcashInterest:.6f} noncashInterest {noncashInterest:.6f} "
                            f"Strike1 {Strike1*100:.0f} Strike2 {Strike2*100:.0f}\n"
                        )
                        spread_check_line = f"{timestamp} : {( 'FILLED' if MKT_Spread > FairPrice else 'Cancelled' )}\n"

                        combo_file_path = os.path.join(output_dir, f"M{m}_U{u}.txt")
                        with open(combo_file_path, 'a', encoding='utf-8') as combo_f:
                            if LOG_PRINT_MODE != 0:
                                print_line(main_line, LOG_PRINT_MODE, combo_f)
                            if SPREAD_CHECK_PRINT_MODE != 0:
                                print_line(spread_check_line, SPREAD_CHECK_PRINT_MODE, combo_f)

                        if LOG_PRINT_MODE != 0:
                            print_line(main_line, LOG_PRINT_MODE)
                        if SPREAD_CHECK_PRINT_MODE != 0:
                            print_line(spread_check_line, SPREAD_CHECK_PRINT_MODE)


def process_batch(batch_files):
    for file_path in batch_files:
        process_single_log_file(file_path)
    gc.collect()


def main():
    log_files = [os.path.join(input_dir, f) for f in os.listdir(input_dir) if f.lower().endswith(".log")]
    total_files = len(log_files)
    processed = 0

    while processed < total_files:
        try:
            num_to_process = int(input(f"\nEnter number of files to process (remaining {total_files-processed}): "))
        except ValueError:
            print("Invalid input, please enter a positive integer.")
            continue

        if num_to_process <= 0:
            print("Please enter a positive integer.")
            continue

        end = min(processed + num_to_process, total_files)
        batch_files = log_files[processed:end]

        print(f"Processing files {processed + 1} to {end} of {total_files}...")
        process_batch(batch_files)

        processed = end

        if processed >= total_files:
            print("\nAll files have been processed.")
            break

        cont = input("Do you want to process more files? (yes/no): ").strip().lower()
        if cont not in ['yes', 'y']:
            print("Terminating program as per user request.")
            break


if __name__ == "__main__":
    main()
