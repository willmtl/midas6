"""Mix: crash-bounce swing trades (drop + RSI playbook) with idle cash in the Mag 7 momentum book (top 2 by 126d, monthly, QQQ > 200d else cash).
2013+, ranked, 0.2% cost. Swing universe: the ST list, or the Mag 7 only."""
import pandas as pd, yfinance as yf
from exits import bracket, days
from mag7 import M7, P, Q, mom, run, stats
from swing_portfolio import sim, trend
from swing_scanner import ST, scan

sw = trend(Q, "sma150")   # 150d: wins on Mag 7, PIT 10 and PIT 20 (mom_pit.py)
mr = run(mom(P, sw=sw))   # momentum book daily returns, 2013+
mb = (1 + mr).cumprod()
qb = (1 + Q.pct_change().fillna(0) * sw.shift().fillna(False)).cumprod().loc["2013":]   # QQQ only above its 200d
U = sorted({t.replace(".", "-") for t in ST} | set(M7))
px = yf.download(U, start="2011-01-01", progress=False, auto_adjust=True, group_by="ticker")
tr = []
for t in U:
    b = px[t].dropna()
    o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    for d, _, k, *_ in scan(t, b.Close, len(b)):
        i = b.index.get_loc(pd.Timestamp(d))
        if d.year >= 2013 and i + 22 <= len(b) and "WATCH" not in k:
            n = days(o, h, l, i, 21, .2, -9)
            tr.append((b.index[i + 1], b.index[i + n], ("25" in k) * -2 + ("30 +" in k) * -1, t, bracket(o, h, l, c, i, 21, .2, -9),
                       pd.Series(c[i + 1:i + n + 1] / o[i + 1], b.index[i + 1:i + n + 1])))
tr.sort(key=lambda q: q[0])
m7 = [q for q in tr if q[3] in M7]
cal = mb.index
print(f"{'':52} 2013-2026 CAGR / DD")
print(f"{'momentum top 2 + switch alone':52} {stats(mr)}")
for lab, T in (("ST list", tr), ("Mag 7 only", m7)):
    for N in (5, 10):
        for park, pl in ((qb, "QQQ above 150d"), (mb, "momentum book")):
            n, cg, dd, e = sim(T, N, .002, cal.to_series(), park, True)
            print(f"swing {lab:10} N={N:<2} idle in {pl:15} trades {n:3}  {cg:5.1f}% {dd:4.0f}%  | 2020+ {stats(e.pct_change().fillna(0)['2020':])}")
    _, _, _, e = sim(T, 10, .002, cal.to_series(), qb, True)
    r = (e.pct_change().fillna(0) + mr) / 2
    print(f"50/50 swing {lab} N=10 (idle QQQ) + momentum      {stats(r)}")
print("open swing signals (last 5 sessions) on the Mag 7:", [r[:3] for t in M7 for r in scan(t, px[t].Close.dropna(), 5)])
