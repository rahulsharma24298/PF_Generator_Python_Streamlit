import time
import random
from datetime import datetime, timedelta

def next_price(current, min_val=50.00, max_val=100.00):
    # Choose change: -0.15, -0.10, -0.05, 0.05, 0.10, or 0.15
    change = random.choice([-0.15, -0.10, -0.05, 0.05, 0.10, 0.15])
    new_price = current + change
    # Clamp into allowed range and round to nearest 0.05
    new_price = max(min_val, min(max_val, new_price))
    new_price = round(new_price / 0.05) * 0.05
    return new_price

def format_timestamp(t):
    timestamp = t.strftime('%Y-%m-%d %H:%M:%S.%f')
    ts_ns = timestamp[:-3] + '000'
    return ts_ns

def gen_row(ts, strike, opt_type, bid, ask):
    return f"{ts} : PF[4104264]Strike{strike}= {24800 if strike==1 else 24500}   {opt_type} Price= {bid:.2f}        {ask:.2f}"

def gen_block(ts, state):
    block = []
    block.append(f"{ts} : PF[4104264]                            BID          ASK")
    # For each bid/ask, update ask first within bounds, bid must be > ask by 0.05-0.15
    for key in state:
        old_ask = state[key]['ask']
        old_bid = state[key]['bid']
        new_ask = next_price(old_ask)
        # Bid always above ask by 0.05-0.15
        bid_change = random.choice([0.05, 0.10, 0.15])
        new_bid = min(new_ask + bid_change, 100.00)
        new_bid = round(new_bid / 0.05) * 0.05
        state[key]['ask'] = new_ask
        state[key]['bid'] = new_bid

    block.append(gen_row(ts, 1, 'CE', state['strike1_ce']['bid'], state['strike1_ce']['ask']))
    block.append(gen_row(ts, 1, 'PE', state['strike1_pe']['bid'], state['strike1_pe']['ask']))
    block.append(gen_row(ts, 2, 'CE', state['strike2_ce']['bid'], state['strike2_ce']['ask']))
    block.append(gen_row(ts, 2, 'PE', state['strike2_pe']['bid'], state['strike2_pe']['ask']))
    return block

if __name__ == "__main__":
    file_name = "Data100.txt"
    duration_minutes = 10
    interval_seconds = 1
    duration_seconds = duration_minutes * 60
    start_time = datetime.now()
    end_time = start_time + timedelta(seconds=duration_seconds)

    # Initial prices; can randomize within allowed range
    state = {
        'strike1_ce': {'bid': 90.85, 'ask': 90.70},
        'strike1_pe': {'bid': 80.10, 'ask': 80.00},
        'strike2_ce': {'bid': 99.95, 'ask': 99.80},
        'strike2_pe': {'bid': 50.15, 'ask': 50.00}
    }

    with open(file_name, "w") as f:
        while datetime.now() < end_time:
            current_time = datetime.now()
            ts = format_timestamp(current_time)
            block = gen_block(ts, state)
            for line in block:
                print(line)  # for monitoring; remove if undesired
                f.write(line + "\n")
            time.sleep(interval_seconds)
