"""Read-only TWS quote: implied move (ATM straddle mid) and puts near a delta for one expiry. Places no orders.
python engine/live/quote_puts.py QQQ 20261224 [--delta 0.20] [--host host.docker.internal] [--port 7496]"""
import argparse
import math
import sys

from ib_async import IB, Option, Stock

ap = argparse.ArgumentParser()
ap.add_argument("sym"); ap.add_argument("exp"); ap.add_argument("--delta", type=float, default=0.20)
ap.add_argument("--host", default="host.docker.internal"); ap.add_argument("--port", type=int, default=7496)
a = ap.parse_args()
ib = IB(); ib.connect(a.host, a.port, clientId=23, readonly=True, timeout=15)
ib.reqMarketDataType(1)
stk = Stock(a.sym, "SMART", "USD"); ib.qualifyContracts(stk)
[t] = ib.reqTickers(stk); spot = t.marketPrice()
if not math.isfinite(spot) or spot <= 0:
    spot = t.close                                             # market closed / no live price: last close
if not math.isfinite(spot) or spot <= 0:
    ib.disconnect(); sys.exit(f"{a.sym}: no spot price (market data unavailable)")
ch = next(c for c in ib.reqSecDefOptParams(a.sym, "", "STK", stk.conId) if c.exchange == "SMART" and c.tradingClass == a.sym)
ks = sorted(k for k in ch.strikes if k * 2 % 1 == 0 and 0.85 * spot <= k <= 1.01 * spot)
if not ks:
    ib.disconnect(); sys.exit(f"{a.sym}: no strikes within 85-101% of spot {spot:.2f}")
atm = min(ks, key=lambda k: abs(k - spot))
cs = ib.qualifyContracts(*[Option(a.sym, a.exp, k, "P", "SMART", tradingClass=ch.tradingClass) for k in ks],
                         Option(a.sym, a.exp, atm, "C", "SMART", tradingClass=ch.tradingClass))
ts = ib.reqTickers(*[c for c in cs if c]); ib.sleep(2)
mid = lambda t: (t.bid + t.ask) / 2
put = {t.contract.strike: t for t in ts if t.contract.right == "P"}
call = next((t for t in ts if t.contract.right == "C"), None)
if call is None or atm not in put:
    print(f"{a.sym} {spot:.2f}  {a.exp} ATM {atm}: ATM call/put did not qualify (no such expiry/strike?) -> no straddle")
else:
    mv = mid(call) + mid(put[atm])
    print(f"{a.sym} {spot:.2f}  {a.exp} ATM {atm} straddle mid {mv:.2f} ({mv / spot:.2%})  range {spot - mv:.2f}-{spot + mv:.2f}")
for k, t in sorted(put.items()):
    g = t.modelGreeks
    d = g.delta if g and g.delta is not None else float("nan")       # IBKR sends greeks with None fields before the model runs
    if abs(abs(d) - a.delta) <= 0.08:
        print(f"P {k:g} bid {t.bid} ask {t.ask} mid {mid(t):.2f} delta {d:.3f} iv {g.impliedVol if g.impliedVol is not None else float('nan'):.1%}")
for v in ib.accountSummary():
    if v.tag in ("TotalCashValue", "NetLiquidation", "ExcessLiquidity", "BuyingPower") and v.currency == "USD":
        print(v.tag, v.value)
ib.disconnect()
