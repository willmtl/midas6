"""Explore 'hold QQQ instead of the wheel while RSI(14) < 30' further (user: "we need to explore further"), 2026-12-20.
A. Is the RSI(14) < 30 bounce real? Next-session returns after RSI < 30 vs all days, QQQ/SPY/IWM/DIA, 2014-19 (never used) and 2020-26.
B. Entry threshold curve 24-36 on the wheel splice (wheel_rsi30_hold.py).
C. Signal at 15:50 (RSI with the 15:50 QQQ price from 5-minute bars as today's close), executed at the close.
shortcut: B and C splice daily returns (wheel.py has no buy-shares step); mid fills, put buy-back ignored."""
import dataclasses, numpy as np, pandas as pd, engine.data as D
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments.wheel import wheel, rules, earnings_block

def rsi(c):
    d = c.diff(); return 100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14).mean())
def st(r): return "%.2f / %.2f / %.2f" % ((((1 + r).prod() ** (252 / len(r)) - 1) * 100), r.mean() / r.std() * np.sqrt(252), ((1 + r).cumprod() / (1 + r).cumprod().cummax().clip(lower=1) - 1).min() * 100)
txt = __doc__ + "\n\nA. Next-session return (%) after a close with RSI(14) < 30 vs all days\n"
rows = []
for tk in ("QQQ", "SPY", "IWM", "DIA"):
    c = D.bars(tk, "2013-01-01")["adj_close"]; r1 = c.pct_change().shift(-1) * 100; s = rsi(c) < 30
    for p, a, b in (("2014-19", "2014", "2019"), ("2020-26", "2020", "2026")):
        x, sg = r1[a:b].dropna(), s[a:b].reindex(r1[a:b].dropna().index)
        first = sg & ~sg.shift(1, fill_value=False)
        rows.append((tk, p, int(sg.sum()), int(first.sum()), x[sg].mean(), (x[sg] > 0).mean() * 100, x[first].mean(), x[sg & ~first].mean(), x.mean(), (x > 0).mean() * 100))
txt += pd.DataFrame(rows, columns=["ticker", "period", "days", "episodes", "next day", "up %", "1st day", "later days", "all days", "all up %"]).round(2).to_string(index=False)

bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ")), "2020-03-02")
eq, _ = wheel(bt, "QQQ", calls=rules(bt, "QQQ")["down+intra"], roll=True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=422_594, puts=~earnings_block(bt.sessions))
C = bt.t["QQQ"].close; w = eq.pct_change().dropna(); q = C.pct_change().reindex(w.index)
R = rsi(C).reindex(w.index)
def splice(sig): on = sig.shift(1, fill_value=False).astype(bool); return w.where(~on, q), int(on.sum())
rows = [("wheel (live)", 0, st(w), st(w[:"2023"]), st(w["2024":]))]
for x in range(24, 37, 2):
    r, n = splice(R < x); rows.append((f"hold QQQ while RSI < {x}", n, st(r), st(r[:"2023"]), st(r["2024":])))
txt += "\n\nB. Entry threshold, CAGR / Sharpe / max DD (%)\n" + pd.DataFrame(rows, columns=["rule", "days", "all", "IS 2020-23", "OOS 2024+"]).to_string(index=False)

raw = D.bars("QQQ", "2013-01-01")["close"]
p1550 = pd.Series({d: (x.iloc[0] if len(x := D.bars_5m("QQQ", d.strftime("%Y-%m-%d")).between_time("15:45", "15:45").close) else np.nan) for d in w.index})
R15 = pd.Series({d: rsi(pd.concat([raw[raw.index < d], pd.Series([p1550[d]], [d])]).tail(400)).iloc[-1] for d in w.index if pd.notna(p1550[d])}).reindex(w.index)
r, n = splice(R15 < 30); r0, n0 = splice(R < 30)
both = ((R15 < 30) != (R < 30)) & ((R15 < 30) | (R < 30))
txt += (f"\n\nC. Signal at 15:50 vs at the close (5-minute bars cover {int(p1550.notna().sum())}/{len(w)} sessions)\n"
        + pd.DataFrame([("close signal", n0, st(r0), st(r0[:"2023"]), st(r0["2024":])), ("15:50 signal", n, st(r), st(r[:"2023"]), st(r["2024":]))],
                       columns=["rule", "days", "all", "IS 2020-23", "OOS 2024+"]).to_string(index=False)
        + "\nDays where the two signals disagree:\n" + pd.DataFrame({"RSI close": R, "RSI 15:50": R15, "QQQ next %": q.shift(-1) * 100})[both].round(2).to_string())
K = ~w.index.isin(pd.to_datetime(["2020-03-13", "2026-11-23"]))   # the two biggest bounce days
txt += "\n\nD. Without 2020-03-13 and 2026-11-23 (all series)\n" + pd.DataFrame([("wheel (live)", st(w[K]), st(w[K]["2024":]))] + [(f"hold QQQ while RSI < {x}", st(r[K]), st(r[K]["2024":])) for x in (30, 32, 34) for r in [splice(R < x)[0]]] + [("15:50 signal < 30", st(splice(R15 < 30)[0][K]), st(splice(R15 < 30)[0][K]["2024":]))], columns=["rule", "all", "OOS 2024+"]).to_string(index=False)
open("engine/reports/wheel_rsi30_explore.txt", "w").write(txt + "\n"); print(txt)
