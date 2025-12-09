import time
import random
import socket
import threading
from datetime import datetime, timedelta

def next_price(current, min_val=0.01, max_val=1000.00):
    # Change price by -0.15 to +0.15 in steps of 0.05
    change = random.choice([-0.15, -0.10, -0.05, 0.05, 0.10, 0.15])
    new_price = current + change
    new_price = max(min_val, min(max_val, new_price))
    new_price = round(new_price / 0.05) * 0.05
    return new_price

def  rough4():
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")


def  rough():
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")

def  rough2():
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    print("No Use No Use")
    

def next_ltp(current, init_ltp, ltp_range=100, step=10):
    move = random.uniform(-step, step)
    new_ltp = current + move
    min_ltp = init_ltp - ltp_range
    max_ltp = init_ltp + ltp_range
    return int(max(min_ltp, min(max_ltp, round(new_ltp))))

def format_timestamp(dt):
    stamp = dt.strftime('%Y-%m-%d %H:%M:%S.%f')
    return stamp[:-3]

def gen_spot_row(ts, ltp):
    return f"{ts} : PF[4104264]SPOT TOKEN 999956 LTP = {ltp}"

def gen_row(ts, strike, opt_type, bid, ask):
    return f"{ts} : PF[4104264]Strike{strike}= {24800 if strike == 1 else 24500}   {opt_type} Price= {bid:.2f}        {ask:.2f}"

def gen_block(ts, spot_ts, ltp, state):
    block = []
    block.append(gen_spot_row(spot_ts, ltp))
    block.append(f"{ts} : PF[4104264]                            BID          ASK")
    for key in state:
        old_bid = state[key]['bid']
        new_bid = next_price(old_bid, min_val=0.01, max_val=1000.00)

        spread = random.choice([0.05, 0.10, 0.15])
        new_ask = new_bid + spread
        new_ask = round(new_ask / 0.05) * 0.05

        state[key]['bid'] = new_bid
        state[key]['ask'] = new_ask

    block.append(gen_row(ts, 1, 'CE', state['strike1_ce']['bid'], state['strike1_ce']['ask']))
    block.append(gen_row(ts, 1, 'PE', state['strike1_pe']['bid'], state['strike1_pe']['ask']))
    block.append(gen_row(ts, 2, 'CE', state['strike2_ce']['bid'], state['strike2_ce']['ask']))
    block.append(gen_row(ts, 2, 'PE', state['strike2_pe']['bid'], state['strike2_pe']['ask']))
    return block

class BroadcastTCPServer(threading.Thread):
    def __init__(self, host='localhost', port=9999):
        super().__init__(daemon=True)
        self.clients = []
        self.host = host
        self.port = port
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.bind((host, port))
        self.sock.listen(5)
        self.lock = threading.Lock()
        self.running = True
        self.start()
    def run(self):
        while self.running:
            try:
                conn, _ = self.sock.accept()
                with self.lock:
                    self.clients.append(conn)
            except Exception:
                pass
    def broadcast(self, message):
        with self.lock:
            for conn in self.clients[:]:
                try:
                    conn.sendall((message+'\n').encode('utf-8'))
                except Exception:
                    self.clients.remove(conn)
    def close(self):
        self.running = False
        for conn in self.clients:
            try: conn.close()
            except Exception: pass
        try: self.sock.close()
        except Exception: pass

if __name__ == "__main__":
    file_name = "Data100.txt"
    duration_minutes = 10
    interval_seconds = 2
    timestamp_interval = 0.5

    init_ltp = 24828
    ltp_range = 100
    ltp_step = 10
    ltp_value = init_ltp
    state = {
        'strike1_ce': {'bid': 90.85, 'ask': 90.70},
        'strike1_pe': {'bid': 80.10, 'ask': 80.00},
        'strike2_ce': {'bid': 304.60, 'ask': 304.65},
        'strike2_pe': {'bid': 16.10, 'ask': 16.20}
    }
    end_time = datetime.now() + timedelta(minutes=duration_minutes)

    tcp_server = BroadcastTCPServer('localhost', 9999)
    print("TCP broadcast server started on localhost:9999")

    try:
        with open(file_name, "w") as f:
            last_packet_time = datetime.now()
            while datetime.now() < end_time:
                now = datetime.now()
                timestamp_line = f"Timestamp: {format_timestamp(now)}"
                print(timestamp_line)
                f.write(timestamp_line + "\n")

                if (now - last_packet_time).total_seconds() >= interval_seconds:
                    spot_now = now - timedelta(milliseconds=400)
                    ts = format_timestamp(now)
                    spot_ts = format_timestamp(spot_now)
                    ltp_value = next_ltp(ltp_value, init_ltp, ltp_range, ltp_step)
                    block = gen_block(ts, spot_ts, ltp_value, state)
                    for line in block:
                        print(line)
                        f.write(line + "\n")
                        tcp_server.broadcast(line)
                    last_packet_time = now
                time.sleep(timestamp_interval)
    finally:
        tcp_server.close()
