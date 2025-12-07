import socket
import re
import threading
import time
import os
from datetime import datetime
from itertools import product

# --- USER CONFIGURABLE FIELDS ---
ATM_CE = 24800
IN_OUT_RANGE = 500
NON_ATM_CE = 24500
EXPM = 2
DTE = 6
stt = 0.00125
BLQ = 75
CASE = "CLOSE"
EXPCost_S = 14195
EXPCost_B = 4495
COUNT_DISPLAY = 60  # seconds
USPD_START = 1
USPD_END = 12
MARGN_INC_START = 1
MARGN_INC_END = 12
OUTPUT_PATH = r"R:\PYTHON\PF_MAKER\DATA_WORKDONE\OUTPUT_COMB"
# --- END USER CONFIGURABLE FIELDS ---

HOST = 'localhost'
PORT = 9999

if not os.path.exists(OUTPUT_PATH):
    os.makedirs(OUTPUT_PATH)

class ComboStats:
    def __init__(self):
        self.true_count = 0
        self.false_count = 0

class MarketDataReceiver:
    def __init__(self):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((HOST, PORT))

        print(f"Configured USPD range: {USPD_START} to {USPD_END}")
        print(f"Configured MARGN_INC range: {MARGN_INC_START} to {MARGN_INC_END}")

        self.combos = list(product(range(USPD_START, USPD_END+1), range(MARGN_INC_START, MARGN_INC_END+1)))

        print(f"Total combinations generated: {len(self.combos)}")
        self.stats = {combo: ComboStats() for combo in self.combos}
        self.lock = threading.Lock()
        self.running = True
        self.buffer = []
        self.reading_packet = False
        self.printed_once = False

    def parse_float(self, s):
        try:
            return float(s)
        except:
            return 0.0

    def parse_packet(self, lines):
        pattern = re.compile(r"Strike(\d+)= (\d+)\s+(CE|PE) Price= ([\d.]+)\s+([\d.]+)")
        strike_data = []
        for line in lines:
            m = pattern.search(line)
            if m:
                strike_num = int(m.group(1))
                strike_val = int(m.group(2))
                option_type = m.group(3)
                bid_price = self.parse_float(m.group(4))
                ask_price = self.parse_float(m.group(5))
                strike_data.append({'strike_num': strike_num, 'strike_val': strike_val,
                                    'option_type': option_type, 'bid': bid_price, 'ask': ask_price})
        return strike_data

    def pick_legs_for_strategy(self, rows):
        sorted_rows = sorted(rows, key=lambda r: max(r['bid'], r['ask']), reverse=True)
        legs = []
        for row in sorted_rows[:2]:  # SELL legs use BID
            exp_cost = EXPCost_S if row['option_type']=='CE' else EXPCost_B
            legs.append({'row': row, 'side': 'SELL', 'price': row['bid'], 'exp_cost': exp_cost})
        for row in sorted_rows[2:]:  # BUY legs use ASK
            exp_cost = EXPCost_S if row['option_type']=='CE' else EXPCost_B
            legs.append({'row': row, 'side': 'BUY', 'price': row['ask'], 'exp_cost': exp_cost})
        return legs

    def calculate_combo(self, strike_rows, combo, file_handle):
        USPD_val, MARGN_INC_val = combo
        legs = self.pick_legs_for_strategy(strike_rows)
        sum_exp_price = sum((leg['price'] * leg['exp_cost'] / 1e7) for leg in legs)
        ask_sum = sum(r['ask'] for r in strike_rows if r['option_type']=='CE' and r['strike_val'] in [24500, 24800])
        bid_sum = sum(r['bid'] for r in strike_rows if r['option_type']=='PE' and r['strike_val'] in [24800, 24500])
        strike_diff = 24800 - 24500
        mkt_spread = (ask_sum - bid_sum) - strike_diff

        currentcashInterest = strike_diff * ((USPD_val/100)/365)*DTE

        ltp_row = next((r for r in strike_rows if r['strike_val']==24800 and r['option_type']=='CE'), None)
        ltp_mid = (ltp_row['bid'] + ltp_row['ask']) / 2 if ltp_row else 0

        noncashInterest = ltp_mid * 2 * (EXPM/100)*((MARGN_INC_val/100)/365)*DTE

        fair_price = sum_exp_price + currentcashInterest + noncashInterest

        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
        prefix = f"{timestamp} : Case 5 :"
        if fair_price < mkt_spread:
            line = (f"{prefix} FairPrice {fair_price:.6f} MKT_Spread {mkt_spread:.6f} "
                    f"Expense_price {sum_exp_price:.6f} currentcashInterest {currentcashInterest:.6f} "
                    f"noncashInterest {noncashInterest:.6f}")
            with self.lock:
                self.stats[combo].true_count += 1
            file_handle.write(line + "\n")
            file_handle.flush()
            # Optional: print(f"(USPD={USPD_val}, MARGN_INC={MARGN_INC_val}) PASS")
        else:
            with self.lock:
                self.stats[combo].false_count += 1
            file_handle.write("Failed spread check\n")
            file_handle.flush()
            # No per-fail print per your request

    def process_packet(self, packet_lines):
        if len(packet_lines) < 6:
            return
        strike_rows = self.parse_packet(packet_lines[1:])
        if len(strike_rows) < 4:
            return

        file_handles = {}
        for combo in self.combos:
            filename = f"Output_USPD{combo[0]}_MARGN{combo[1]}.txt"
            filepath = os.path.join(OUTPUT_PATH, filename)
            file_handles[combo] = open(filepath, "a")
        try:
            for combo in self.combos:
                self.calculate_combo(strike_rows, combo, file_handles[combo])
        finally:
            for fh in file_handles.values():
                fh.close()

        # Print the count report immediately after first packet
        if not self.printed_once:
            self.printed_once = True
            self.print_counts()

    def print_counts(self):
        with self.lock:
            print("\nCombination\tSPDCHK_TRUE_Count\tSPDCHK_FALSE_Count")
            for combo in sorted(self.stats.keys()):
                s = self.stats[combo]
                print(f"(USPD={combo[0]}, MARGN_INC={combo[1]})\t{s.true_count}\t{s.false_count}")
        print("-----------------------------\n")

    def print_stats_periodically(self):
        while self.running:
            time.sleep(COUNT_DISPLAY)
            self.print_counts()

    def run(self):
        # Start periodic stats thread
        stats_thread = threading.Thread(target=self.print_stats_periodically, daemon=True)
        stats_thread.start()

        while self.running:
            try:
                data = self.sock.recv(4096).decode('utf-8')
                if not data:
                    continue
                lines = data.strip().split('\n')
                for line in lines:
                    line = line.strip()
                    if "BID          ASK" in line:
                        if self.reading_packet and self.buffer:
                            self.process_packet(self.buffer)
                        self.buffer = [line]
                        self.reading_packet = True
                    elif self.reading_packet:
                        self.buffer.append(line)
                        if len(self.buffer) >= 6:
                            self.process_packet(self.buffer)
                            self.buffer = []
                            self.reading_packet = False
            except KeyboardInterrupt:
                print("Exiting...")
                self.running = False
                break
            except Exception as e:
                print(f"Exception: {e}")
        self.sock.close()

if __name__ == "__main__":
    receiver = MarketDataReceiver()
    receiver.run()
