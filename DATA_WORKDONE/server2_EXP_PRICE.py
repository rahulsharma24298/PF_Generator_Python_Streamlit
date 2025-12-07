import socket
import threading
import re
from datetime import datetime

# User provided constants and initial parameters
ATM_CE = 24800
IN_OUT_RANGE = 500
NON_ATM_CE = 24500
EXPM = 2
MARGN_INC = 4
MARGN_RDC = 6
DTE = 6
USPD = 12
stt = 0.00125
BLQ = 75
CASE = "CLOSE"
EXPCost_S = 14195
EXPCost_B = 4495

# Regular expression patterns to parse lines
bid_ask_header_pattern = re.compile(r"^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+) : PF\[4104264\]\s+BID\s+ASK$")
strike_price_pattern = re.compile(
    r"^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d+) : PF\[4104264\]Strike(?P<strike>\d+)= (?P<strike_price>\d+) +(?P<opt_type>CE|PE) Price= (?P<bid>\d+\.\d+) +(?P<ask>\d+\.\d+)$"
)

# TCP client connects to localhost's broadcast port
HOST = 'localhost'
PORT = 9999

def calculate_and_output(timestamp, strike_data):
    # strike_data is a list of dicts with keys: strike, strike_price, opt_type, bid, ask (all as strings or float)

    # Sort in descending order by price; deciding price field: use ask for CE, bid for PE as per user instruction
    def price_for_sort(item):
        if item['opt_type'] == 'CE':
            return float(item['ask'])
        else:
            return float(item['bid'])

    strike_data_sorted = sorted(strike_data, key=price_for_sort, reverse=True)

    # Calculate Exp_Price rows as per formulas:
    # For Strike2 CE: (ask price * EXPCost_S) / 10,000,000
    # For Strike1 CE: (bid price * EXPCost_B) / 10,000,000
    # For Strike1 PE: (ask price * EXPCost_S) / 10,000,000
    # For Strike2 PE: (bid price * EXPCost_B) / 10,000,000

    Exp_Price_sum = 0
    for item in strike_data_sorted:
        strike_num = int(item['strike'])
        opt = item['opt_type']
        bid = float(item['bid'])
        ask = float(item['ask'])

        exp_price = 0
        if strike_num == 2 and opt == 'CE':
            exp_price = (ask * EXPCost_S) / 10000000
        elif strike_num == 1 and opt == 'CE':
            exp_price = (bid * EXPCost_B) / 10000000
        elif strike_num == 1 and opt == 'PE':
            exp_price = (ask * EXPCost_S) / 10000000
        elif strike_num == 2 and opt == 'PE':
            exp_price = (bid * EXPCost_B) / 10000000
        Exp_Price_sum += exp_price

    # currentcashInterest calculation:
    # ((Strike1 - Strike2) * ((USPD/100)/365) * DTE)
    # Use strike prices as int
    strike1_price = next((int(item['strike_price']) for item in strike_data if int(item['strike']) == 1), 0)
    strike2_price = next((int(item['strike_price']) for item in strike_data if int(item['strike']) == 2), 0)
    currentcashInterest = (strike1_price - strike2_price) * ((USPD / 100) / 365) * DTE

    # noncashInterest = LTP * 2 * (EXPM/100) * ((MARGN_INC/100)/365) * DTE
    # LTP not part of strike data; need to receive spot token LTP from broadcasted data and store to use here
    global current_ltp
    noncashInterest = current_ltp * 2 * (EXPM / 100) * ((MARGN_INC / 100) / 365) * DTE

    # FairPrice = sum of Exp_Price + currentcashInterest + noncashInterest
    FairPrice = Exp_Price_sum + currentcashInterest + noncashInterest

    output_line = (f"{timestamp} : Case 5 : FairPrice {FairPrice:.6f} Expense_price {Exp_Price_sum:.6f} "
                   f"currentcashInterest {currentcashInterest:.6f} noncashInterest {noncashInterest:.6f}")

    print(output_line)
    with open("ThiswillWork.txt", "a") as f:
        f.write(output_line + "\n")

# Global variable to store last spot token LTP
current_ltp = 0

def client_thread():
    global current_ltp
    buffer = []
    bid_ask_detected = False
    strike_lines = []

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.connect((HOST, PORT))
        s_file = s.makefile()  # for easy readline()

        for line in s_file:
            line = line.strip()
            # Check for SPOT TOKEN LTP line
            if "SPOT TOKEN" in line:
                # Extract LTP
                m = re.match(r"^(?P<timestamp>\S+ \S+) : PF\[4104264\]SPOT TOKEN 999956 LTP = (?P<ltp>\d+)", line)
                if m:
                    current_ltp = int(m.group("ltp"))

            # Detect BID ASK header line
            if bid_ask_header_pattern.match(line):
                # Reset collections, mark detected
                bid_ask_detected = True
                strike_lines = []
                timestamp = bid_ask_header_pattern.match(line).group("timestamp")
                continue

            # Collect strike price lines only if header detected
            if bid_ask_detected:
                m = strike_price_pattern.match(line)
                if m:
                    strike_info = {
                        'timestamp': m.group("timestamp"),
                        'strike': m.group("strike"),
                        'strike_price': m.group("strike_price"),
                        'opt_type': m.group("opt_type"),
                        'bid': m.group("bid"),
                        'ask': m.group("ask")
                    }
                    strike_lines.append(strike_info)

                    # Once we have 4 strike lines, process the data
                    if len(strike_lines) == 4:
                        calculate_and_output(timestamp, strike_lines)
                        bid_ask_detected = False
                        strike_lines = []
                    continue

# Running client thread
if __name__ == "__main__":
    print(f"Connecting to broadcast server at {HOST}:{PORT}")
    client_thread()
