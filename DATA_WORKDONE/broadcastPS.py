import time
import random
from datetime import datetime, timedelta

def get_price_pair():
    ask = round(random.uniform(50, 100) / 0.05) * 0.05
    bid = min(ask + random.choice([0.05, 0.10, 0.15, 0.20]), 100.00)
    bid = round(bid / 0.05) * 0.05
    return bid, ask

def format_timestamp(t):
    timestamp = t.strftime('%Y-%m-%d %H:%M:%S.%f')
    ts_ns = timestamp[:-3] + '000'
    return ts_ns

def gen_row(ts, strike, opt_type, bid, ask):
    return f"{ts} : PF[4104264]Strike{strike}= {24800 if strike==1 else 24500}   {opt_type} Price= {bid:.2f}        {ask:.2f}"

def gen_block(ts):
    block = []
    block.append(f"{ts} : PF[4104264]                            BID          ASK")
    bid1_ce, ask1_ce = get_price_pair()
    bid1_pe, ask1_pe = get_price_pair()
    bid2_ce, ask2_ce = get_price_pair()
    bid2_pe, ask2_pe = get_price_pair()
    block.append(gen_row(ts, 1, 'CE', bid1_ce, ask1_ce))
    block.append(gen_row(ts, 1, 'PE', bid1_pe, ask1_pe))
    block.append(gen_row(ts, 2, 'CE', bid2_ce, ask2_ce))
    block.append(gen_row(ts, 2, 'PE', bid2_pe, ask2_pe))
    return block

if __name__ == "__main__":
    file_name = "Data100.txt"
    duration_minutes = 10
    interval_seconds = 1
    duration_seconds = duration_minutes * 60
    start_time = datetime.now()
    end_time = start_time + timedelta(seconds=duration_seconds)

    with open(file_name, "w") as f:
        while datetime.now() < end_time:
            current_time = datetime.now()
            ts = format_timestamp(current_time)
            block = gen_block(ts)
            for line in block:
                print(line)  # for monitoring; remove if undesired
                f.write(line + "\n")
            # Sleep to ensure ~1 second interval
            time.sleep(interval_seconds)
