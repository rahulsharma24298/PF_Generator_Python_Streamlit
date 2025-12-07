import socket
import re
from datetime import datetime

# Constants as per your spec
ATM_CE = 24800
IN_OUT_RANGE = 500
NON_ATM_CE = 24500
EXPM = 2
MARGN_INC = 4
MARGN_RDC = 6
DTE = 6
USPD = 12
STT = 0.00125
BLQ = 75
CASE = "CLOSE"
EXPCost_S = 14195
EXPCost_B = 4495

HOST = 'localhost'
PORT = 9999

def parse_price_line(line):
    # Expect format: "Timestamp : PF[4104264]StrikeN= XXXX   XX Price= bid       ask"
    regex = re.compile(r"Strike(\d)= (\d+) +([CP]{2}) Price= ([\d\.]+) +([\d\.]+)")
    m = regex.search(line)
    if m:
        strike_idx = int(m.group(1))
        strike_price = int(m.group(2))
        opt_type = m.group(3)
        bid = float(m.group(4))
        ask = float(m.group(5))
        return (strike_idx, strike_price, opt_type, bid, ask)
    return None

def actual_calculations(prices_dict, spot_ltp, timestamp):
    # Sort prices descending by price (ask for CE, PE)
    # We'll create a list of tuples with (desc_price, info)
    sort_list = []

    # We process as per instructions to prepare calculation input

    # For sorting, use price = max(bid, ask) for each entry
    for key, val in prices_dict.items():
        # CE or PE is in key like 'strike1_ce'
        # Use ask price for CE and PE as the main price to sort (per your instructions clarification)
        # But in your example you sort by Price column descending, and from example using ASK for CE and PE
        sort_price = max(val['bid'], val['ask'])
        sort_list.append((sort_price, key, val))

    # Sort descending by price (based on ask)
    sort_list.sort(key=lambda x: x[0], reverse=True)

    # Compute Exp_Price for each row using rules:
    sum_exp_price = 0.0
    exp_price_values = {}

    for price, key, val in sort_list:
        strike_num = 1 if 'strike1' in key else 2
        option_type = 'CE' if 'ce' in key else 'PE'
        price_used = val['ask'] if option_type == 'CE' else val['bid']

        # Apply formula depending on option and strike as per instructions:
        # Strike2 CE and Strike1 PE use (price * EXPCost_S) / 10,000,000
        # Strike1 CE and Strike2 PE use (price * EXPCost_B) / 10,000,000

        if (strike_num == 2 and option_type == 'CE') or (strike_num == 1 and option_type == 'PE'):
            # EXPCost_S
            exp_price = (price_used * EXPCost_S) / 10_000_000
        else:
            # EXPCost_B
            exp_price = (price_used * EXPCost_B) / 10_000_000

        exp_price_values[key] = exp_price
        sum_exp_price += exp_price

    # Calculate currentcashInterest
    strike1_val = ATM_CE
    strike2_val = NON_ATM_CE
    currentcashInterest = ((strike1_val - strike2_val) * ((USPD / 100) / 365) * DTE)

    # Calculate noncashInterest
    noncashInterest = (spot_ltp * 2 * (EXPM / 100) * ((MARGN_INC / 100) / 365) * DTE)

    # Calculate FairPrice
    FairPrice = sum_exp_price + currentcashInterest + noncashInterest

    # Construct output line
    out_line = (f"{timestamp} : Case 5 : FairPrice {FairPrice:.6f} Expense_price {sum_exp_price:.6f} "
                f"currentcashInterest {currentcashInterest:.6f} noncashInterest {noncashInterest:.6f}")

    return out_line

def main():
    prices = {}
    spot_ltp = None
    capturing_data = False
    packet_lines = 0
    timestamp_for_packet = None

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s, \
            open("ThiswillWork.txt", "w") as outfile:
        s.connect((HOST, PORT))
        s_file = s.makefile()  # To read lines easily

        print("Connected to broadcast server and listening...")

        for line in s_file:
            line = line.strip()
            if not line:
                continue

            # Parse spot LTP line
            if "SPOT TOKEN 999956 LTP" in line:
                # Extract timestamp and LTP
                try:
                    timestamp = line.split(" : ")[0]
                    ltp = float(line.split("LTP = ")[1])
                    spot_ltp = ltp
                except Exception:
                    spot_ltp = None
                # Reset prices dict for new packet
                prices = {}
                capturing_data = False
                packet_lines = 0
                timestamp_for_packet = None
                continue

            # Detect BID ASK header line ("BID ASK" line)
            if "BID          ASK" in line:
                # Start capturing next 4 lines which have strike prices
                capturing_data = True
                packet_lines = 0
                # Keep timestamp from this line for output prefix
                timestamp_for_packet = line.split(" : ")[0]
                continue

            if capturing_data and packet_lines < 4:
                parsed = parse_price_line(line)
                if parsed:
                    strike_idx, strike_price, opt_type, bid, ask = parsed
                    key = f"strike{strike_idx}_{opt_type.lower()}"
                    prices[key] = {'strike': strike_price, 'bid': bid, 'ask': ask}
                packet_lines += 1

                if packet_lines == 4:
                    # We have full packet data: calculate and output
                    if spot_ltp is not None and timestamp_for_packet is not None:
                        output_line = actual_calculations(prices, spot_ltp, timestamp_for_packet)
                        print(output_line)
                        outfile.write(output_line + "\n")
                        outfile.flush()
                    capturing_data = False

if __name__ == "__main__":
    main()
