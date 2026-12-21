"""mix.py (4% day swing trades, idle cash in the Mag 7 momentum book) with beta drift states on the swing entries
and longer holds. ST list, 2013+, ranked, 0.2% cost, +20% target, no stop."""
import pandas as pd, yfinance as yf
from beta_drift import monitor
from exits import bracket, days
from mag7 import M7, Q, P, mom, run, stats
from swing_portfolio import sim
from swing_scanner import ST, scan

NAME = {0: "WARMUP", 1: "STABLE", 2: "BETA UP", 3: "BETA DOWN", 4: "DECOUPLING"}
U = sorted({t.replace(".", "-") for t in ST} | set(M7))
px = yf.download(U + ["SPY"], start="2009-01-01", progress=False, auto_adjust=True, group_by="ticker")
STATE = {t: monitor(px[t].Close.dropna(), px["SPY"].Close.reindex(px[t].Close.dropna().index))[2] for t in U}

sw = Q > Q.rolling(200).mean()
mr = run(mom(P, sw=sw))
mb = (1 + mr).cumprod()
cal = mb.index.to_series()


def trades(H, skip=(), sl=-9, gate=None, wait=0, above="h"):
    """gate(t, signal date) -> bool; wait > 0: buy only after a close above the signal day's high (above='h'), close ('c') or mid-range ('m') within wait sessions"""
    tr = []
    for t in U:
        b = px[t].dropna()
        o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
        st = STATE[t].reindex(b.index).fillna(0)
        for d, _, k, *_ in scan(t, b.Close, len(b)):
            i = b.index.get_loc(pd.Timestamp(d))
            if wait:
                j = next((j for j in range(i + 1, min(i + wait + 1, len(b))) if c[j] > (h[i] if above == "h" else c[i] if above == "c" else (h[i] + l[i]) / 2)), None)
                if j is None:
                    continue
                i = j
            if d.year >= 2013 and i + H + 1 <= len(b) and "WATCH" not in k and NAME[int(st.iloc[i])] not in skip and (gate is None or gate(t, b.index[i])):
                n = days(o, h, l, i, H, .2, sl)
                tr.append((b.index[i + 1], b.index[i + n], ("25" in k) * -2 + ("30 +" in k) * -1, t, bracket(o, h, l, c, i, H, .2, sl),
                           pd.Series(c[i + 1:i + n + 1] / o[i + 1], b.index[i + 1:i + n + 1])))
    return sorted(tr, key=lambda q: q[0])


if __name__ == "__main__":
    print(f"{'':48} 2013+ CAGR / DD / Sharpe")
    print(f"{'momentum book alone':48} {stats(mr)}")
    for H in (21, 42, 63):
        for lab, skip in (("all", ()), ("skip BETA UP + DECOUPLING", ("BETA UP", "DECOUPLING")), ("only STABLE", ("BETA UP", "BETA DOWN", "DECOUPLING", "WARMUP"))):
            T = trades(H, skip)
            for N in (5, 10):
                n, cg, dd, e = sim(T, N, .002, cal, mb, True)
                print(f"{H}d {lab:26} N={N:<2} trades {n:3}  {stats(e.pct_change().fillna(0))}  | 2020+ {stats(e.pct_change().fillna(0)['2020':])}")
