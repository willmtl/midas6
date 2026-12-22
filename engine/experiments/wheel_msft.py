"""MSFT wheel (sell cash-secured put; once assigned, sell calls), $422,594, EOD chains at the close (no 15:50 MSFT chains).
Versus the same QQQ wheel at the close and MSFT buy-hold. Earnings skip = no new put within 10 days before MSFT reports. 2026-12-21."""
import dataclasses, pandas as pd
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
DOC = __doc__
def st(e):
    r = e.pct_change().dropna(); f = lambda r: "%6.2f / %5.2f / %6.2f" % (((1 + r).prod() ** (252 / len(r)) - 1) * 100, r.mean() / r.std() * 252 ** .5, ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
    return f"{f(r)} | {f(r[:'2023'])} | {f(r['2024':])}"
out = [DOC, f"{'':52s} full 2020-03..           | IS 2020-23               | OOS 2024+                | assigned"]
for tk in ("MSFT", "QQQ"):
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", tk)), "2020-03-02")
    eb = ~WH.earnings_block(bt.sessions, names=("MSFT",) if tk == "MSFT" else ("AAPL", "MSFT", "NVDA", "AMZN", "META", "GOOGL"))
    allc = pd.Series(True, bt.sessions)
    for lbl, kw in [('live rules (0.20 put 7d, 0.50 call on weak days)', dict(calls=WH.rules(bt, tk)["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, puts=eb)),
                    ('plain (0.20 put 7d, 0.20 call 7d)', dict(calls=allc, pd_=0.20, dte=7, cd=0.20, puts=eb)),
                    ('plain, monthly (0.20 put 30d, 0.20 call 30d)', dict(calls=allc, pd_=0.20, dte=30, cd=0.20, puts=eb))]:
        e, log = WH.wheel(bt, tk, cap=422_594, **kw)
        out.append(f"{tk + ' ' + lbl:52s} {st(e)} | {sum(x[1] == 'assigned' for x in log)}")
    c = bt.t[tk].bars.adj_close.reindex(bt.sessions); out.append(f"{tk + ' buy-hold':52s} {st(c)}")
print('\n'.join(out)); open('engine/reports/wheel_msft.txt', 'w').write('\n'.join(out) + '\n')
