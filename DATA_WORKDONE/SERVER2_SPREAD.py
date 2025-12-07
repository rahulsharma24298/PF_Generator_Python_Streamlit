import socket
import threading
from datetime import datetime
import re

# User-configurable constants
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

# TCP client connection info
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
                'ask': ask_price
            })
    return strike_data

def calculate_exp_price(row):
    """
    Calculates Exp_Price for given row:
    - CE uses ask price * EXPCost_S / 10 million
    - PE uses bid price * EXPCost_B / 10 million
    """
    if row['option_type'] == 'CE':
        return (row['ask'] * EXPCost_S) / 1e7
    elif row['option_type'] == 'PE':
        return (row['bid'] * EXPCost_B) / 1e7
    else:
        return 0.0

def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.connect((HOST, PORT))
    file_out = open("ThiswillWork.txt", "w")

    buffer = []
    reading_packet = False

    try:
        while True:
            data = sock.recv(4096).decode('utf-8')
            if not data:
                break
            lines = data.strip().split('\n')
            for line in lines:
                line = line.strip()
                if "BID          ASK" in line:
                    # Process previous packet if any
                    if reading_packet and buffer:
                        process_packet(buffer, file_out)
                    buffer = [line]
                    reading_packet = True
                elif reading_packet:
                    buffer.append(line)
                    if len(buffer) >= 6:
                        process_packet(buffer, file_out)
                        buffer = []
                        reading_packet = False
    except KeyboardInterrupt:
        print("Exiting and closing connection...")
    finally:
        file_out.close()
        sock.close()

def process_packet(packet_lines, file_out):
    """
    Process the gathered packet to calculate and print output line.
    """
    if len(packet_lines) < 6:
        return

    ts_match = re.match(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}\.\d{3})", packet_lines[0])
    if not ts_match:
        return
    timestamp = ts_match.group(1) + " : "

    strike_rows = parse_packet(packet_lines[1:])
    if not strike_rows or len(strike_rows) < 4:
        return

    strike_rows.sort(key=lambda row: max(row['bid'], row['ask']), reverse=True)

    exp_prices = [calculate_exp_price(row) for row in strike_rows]
    sum_exp_price = sum(exp_prices)

    # Updated MKT_Spread formula:
    # sum ASK Prices of (24500 CE + 24800 CE)
    ask_sum = sum(r['ask'] for r in strike_rows if r['option_type'] == 'CE' and r['strike_val'] in [24500, 24800])
    # sum BID Prices of (24800 PE + 24500 PE)
    bid_sum = sum(r['bid'] for r in strike_rows if r['option_type'] == 'PE' and r['strike_val'] in [24800, 24500])

    strike_diff = 24800 - 24500
    mkt_spread = (ask_sum - bid_sum) - strike_diff

    currentcashInterest = strike_diff * ((USPD / 100) / 365) * DTE

    # Estimate LTP from Strike1 CE mid price
    ltp_estimate = (next((r for r in strike_rows if r['strike_val']==24800 and r['option_type']=='CE'), None))
    if ltp_estimate:
        ltp_mid = (ltp_estimate['bid'] + ltp_estimate['ask']) / 2
    else:
        ltp_mid = 0

    noncashInterest = ltp_mid * 2 * (EXPM / 100) * ((MARGN_INC / 100) / 365) * DTE

    fair_price = sum_exp_price + currentcashInterest + noncashInterest

    output_line = (
        f"{timestamp}Case 5 : FairPrice {fair_price:.6f} MKT_Spread {mkt_spread:.6f} "
        f"Expense_price {sum_exp_price:.6f} currentcashInterest {currentcashInterest:.6f} "
        f"noncashInterest {noncashInterest:.6f}"
    )

    print(output_line)
    file_out.write(output_line + "\n")
    file_out.flush()

if __name__ == "__main__":
    main()
