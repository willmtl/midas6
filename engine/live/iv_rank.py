"""Read-only TWS IV rank: IBKR's 30-day implied vol now vs its 1-year daily range. Places no orders.
python engine/live/iv_rank.py QQQ NVDA ... [--host host.docker.internal] [--port 7496]"""
import argparse

from ib_async import IB, Stock

ap = argparse.ArgumentParser()
ap.add_argument("syms", nargs="+")
ap.add_argument("--host", default="host.docker.internal"); ap.add_argument("--port", type=int, default=7496)
a = ap.parse_args()
ib = IB(); ib.connect(a.host, a.port, clientId=24, readonly=True, timeout=15)
for s in a.syms:
    stk = Stock(s, "SMART", "USD"); ib.qualifyContracts(stk)
    iv = [b.close for b in ib.reqHistoricalData(stk, "", "1 Y", "1 day", "OPTION_IMPLIED_VOLATILITY", True)]
    if not iv:
        print(s, "no IV history"); continue
    now, lo, hi = iv[-1], min(iv), max(iv)
    pct = sum(v < now for v in iv) / len(iv)
    print(f"{s:6} IV30 {now:.1%}  1y low {lo:.1%} high {hi:.1%}  IV rank {f'{(now - lo) / (hi - lo):.0%}' if hi > lo else 'n/a'}  IV percentile {pct:.0%}")
ib.disconnect()
