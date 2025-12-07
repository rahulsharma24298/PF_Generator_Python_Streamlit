import socket
import threading
import time
from datetime import datetime
import re

# --- USER CONFIGURABLE FIELDS ---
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
TIME_INTERVAL_MIN = 0.0333    # Change this to 1,2,5 etc as needed. Interval in minutes.
# --- END USER CONFIGURABLE FIELDS ---

HOST = 'localhost'
PORT = 9999

def parse_float(s):
    try:
        return float(s)
    except:
        return 0.0

def parse_packet(lines):
    """
    Parse the strike price rows below the BID ASK header.
    Returns list of dicts with strike_num, strike_val, option_type, bid, ask.
    """
    strike_data = []
    pattern = re.compile(
        r"Strike(\d+)= (\d+)\s+(CE|PE) Price= ([\d.]+)\s+([\d.]+)"
    )
    for line in lines:
        m = pattern.search(line)
        if m:
            strike_num = int(m.group(1))
            strike_val = int(m.group(2))
            option_type = m.group(3)
            bid_price = parse_float(m.group(4))
            ask_price = parse_float(m.group(5))

            strike_data.append({
                'strike_num': strike_num,
                'strike_val': strike_val,
                'option_type': option_type,
                'bid': bid_price,
                'ask': ask_price,
                'raw': line
            })
    return strike_data

def pick_legs_for_strategy(rows):
    """
    Sort descending by max(bid, ask) price. For top 2 (sell), pick BID; for below 2 (buy), pick ASK.
    Returns list of dicts, each with: row, side (SELL/BUY), transact_price, exp_cost_used
    """
    sorted_rows = sorted(rows, key=lambda row: max(row['bid'], row['ask']), reverse=True)
    legs = []
    # SELL legs (first 2, pick BID)
    for row in sorted_rows[:2]:
        if row['option_type'] == 'CE':
            exp_cost = EXPCost_S
        else:
            exp_cost = EXPCost_B
        legs.append({'row': row, 'side': 'SELL', 'transact_price': row['bid'], 'exp_cost_used': exp_cost})
    # BUY legs (last 2, pick ASK)
    for row in sorted_rows[2:]:
        if row['option_type'] == 'CE':
            exp_cost = EXPCost_S
        else:
            exp_cost = EXPCost_B
        legs.append({'row': row, 'side': 'BUY', 'transact_price': row['ask'], 'exp_cost_used': exp_cost})
    return legs

def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((HOST, PORT))
    file_out = open("ThiswillWork.txt", "w")
    TIME_INTERVAL_SEC = TIME_INTERVAL_MIN * 60

    buffer = []
    reading_packet = False
    last_processed_time = None

    def wait_for_packet():
        """ Wait for next full packet (BID/ASK + 4 strikes) and parse. """
        inner_buffer = []
        collecting = False
        while True:
            data = sock.recv(4096).decode('utf-8')
            if not data:
                continue
            lines = data.strip().split('\n')
            for line in lines:
                line = line.strip()
                if "BID          ASK" in line:
                    inner_buffer = [line]
                    collecting = True
                elif collecting:
                    inner_buffer.append(line)
                    if len(inner_buffer) >= 6:
                        return inner_buffer
            # If we exit for loop, it will continue waiting for valid lines

    try:
        # Immediate first run
        packet = wait_for_packet()
        do_calculation_and_output(packet, file_out)
        last_processed_time = time.time()

        while True:
            wait_time = TIME_INTERVAL_SEC - (time.time() - last_processed_time)
            if wait_time > 0:
                time.sleep(wait_time)
            packet = wait_for_packet()
            do_calculation_and_output(packet, file_out)
            last_processed_time = time.time()
    except KeyboardInterrupt:
        print("Exiting and closing connection...")
    finally:
        file_out.close()
        sock.close()

def do_calculation_and_output(packet_lines, file_out):
    """
    Calculate legs, MKT_Spread, use PICK strategy (SELL top 2 BID, BUY last 2 ASK), show output only for FairPrice < MKT_Spread
    """
    if len(packet_lines) < 6:
        return

    # Extract timestamp
    ts_match = re.match(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3})", packet_lines[0])
    if not ts_match:
        return
    timestamp = ts_match.group(1) + " : "

    strike_rows = parse_packet(packet_lines[1:])
    if not strike_rows or len(strike_rows) < 4:
        return

    legs = pick_legs_for_strategy(strike_rows)

    # Calculate Exp_Price for each leg
    exp_prices = []
    for leg in legs:
        exp_p = (leg['transact_price'] * leg['exp_cost_used']) / 1e7
        exp_prices.append(exp_p)
    sum_exp_price = sum(exp_prices)

    # --- MKT_Spread updated logic ---
    # Sum ASK Prices of (24500 CE + 24800 CE)
    ask_sum = sum(r['ask'] for r in strike_rows if r['option_type'] == 'CE' and r['strike_val'] in [24500, 24800])
    # Sum BID Prices of (24800 PE + 24500 PE)
    bid_sum = sum(r['bid'] for r in strike_rows if r['option_type'] == 'PE' and r['strike_val'] in [24800, 24500])
    strike_diff = 24800 - 24500
    mkt_spread = (ask_sum - bid_sum) - strike_diff

    # --- Cash and noncash interest ---
    currentcashInterest = strike_diff * ((USPD / 100) / 365) * DTE
    # Use mid price of Strike1 CE as LTP estimate for noncashInterest
    ltp_estimate = (next((r for r in strike_rows if r['strike_val'] == 24800 and r['option_type'] == 'CE'), None))
    if ltp_estimate:
        ltp_mid = (ltp_estimate['bid'] + ltp_estimate['ask']) / 2
    else:
        ltp_mid = 0
    noncashInterest = ltp_mid * 2 * (EXPM / 100) * ((MARGN_INC / 100) / 365) * DTE

    fair_price = sum_exp_price + currentcashInterest + noncashInterest

    if fair_price < mkt_spread:
        output_line = (
            f"{timestamp}Case 5 : FairPrice {fair_price:.6f} MKT_Spread {mkt_spread:.6f} "
            f"Expense_price {sum_exp_price:.6f} currentcashInterest {currentcashInterest:.6f} "
            f"noncashInterest {noncashInterest:.6f}"
        )
        print(output_line)
        file_out.write(output_line + "\n")
        file_out.flush()
    else:
        print("Failed spread check")

if __name__ == "__main__":
    main()
