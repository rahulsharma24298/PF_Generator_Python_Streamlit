import time
import random
from datetime import datetime, timedelta

def get_price_pair():
    # Generate ask in multiples of 0.05, between 50.00 and 100.00
    ask = round(random.uniform(50, 100) / 0.05) * 0.05
    # Bid will always be greater than ask by at least 0.05
    # Limit bid so it does not exceed 100.00
    bid = min(ask + random.choice([0.05, 0.10, 0.15, 0.20]), 100.00)
    bid = round(bid / 0.05) * 0.05
    return bid, ask

def format_timestamp(start_time, interval_us, cycles):
    # Each interval is 100 microseconds (us) = 0.0001 seconds
    t = start_time + timedelta(microseconds=interval_us * cycles)
    # .strftime only goes up to microseconds, so pad ns manually
    timestamp = t.strftime('%Y-%m-%d %H:%M:%S.%f')
    # Convert microsecond to nanosecond precision (keep first 3 digits of microseconds and add 3 zeros for ns)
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
    start_time = datetime.now()
    interval_us = 100000  # microseconds

    with open(file_name, "w") as f:
        cycles = 0
        # For demonstration, generate 1000 intervals. You can adjust this.
        for _ in range(1000):
            ts = format_timestamp(start_time, interval_us, cycles)
            block = gen_block(ts)
            for line in block:
                print(line)  # Replace/send this line according to your use-case
                f.write(line + "\n")
            cycles += 1
            time.sleep(interval_us / 1_000_000.0)  # Sleep for 100 microseconds
