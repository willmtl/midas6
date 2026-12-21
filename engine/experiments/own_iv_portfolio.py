# swing_scanner.py stock BUY signals 2020+ (yfinance, +20% target, no stop, 21d) in the swing_portfolio.py sim: all signals vs only those whose
# own 30d ATM IV is not lower than its peak 5-45 sessions earlier vs IV-not-lower ranked first. Cached EOD chains only.
# Run: PYTHONPATH=/app:/app/backend python -u engine/experiments/own_iv_portfolio.py
import pandas as pd, yfinance as yf
from engine import data
from exits import bracket, days
from swing_scanner import ST, scan, atm_iv
from swing_portfolio import sim

px = yf.download(ST + ["SPY"], start="2019-01-01", auto_adjust=True, progress=False, group_by="ticker")
spy = px["SPY"].Close.loc["2020-03":]
tr = []
for t in ST:
    b, tk = px[t].dropna(), t.replace("-", ".")
    o, h, l, c = (b[k].values for k in ("Open", "High", "Low", "Close"))
    sig = [(pd.Timestamp(d), k) for d, _, k, *_ in scan(t, b.Close, len(b)) if d >= spy.index[0].date()]
    if not sig:
        continue
    g = [pd.read_parquet(q) for q in sorted((data.ROOT / "chain_eod" / tk).glob("20*.parquet")) if q.stem[:4] >= "2019"]
    g = [x for x in g if len(x)]
    s = atm_iv(pd.concat(g).astype({"date": "datetime64[ns]", "expiration": "datetime64[ns]"}).drop_duplicates(["date", "expiration", "strike", "right"]),
               data.bars(tk).close) if g else pd.Series(dtype=float, index=pd.DatetimeIndex([]))
    for f, k in sig:
        i = b.index.get_loc(f)
        if i + 22 > len(b):
            continue
        w = s[(s.index <= f) & (s.index > f - pd.Timedelta(days=70))]
        ok = None if w.empty or w.index[-1] != f or len(w) < 30 else w.iloc[-1] >= w.iloc[-46:-5].max()
        n = days(o, h, l, i, 21, .2, -9)
        tr.append((ok, (b.index[i + 1], b.index[i + n], ("25" in k) * -2 + ("30 +" in k) * -1 - 3 * bool(ok), t, bracket(o, h, l, c, i, 21, .2, -9),
                        pd.Series(c[i + 1:i + n + 1] / o[i + 1], b.index[i + 1:i + n + 1]))))
o = pd.DataFrame([(ok, q[4]) for ok, q in tr], columns=["ok", "r"])
print("per trade by IV flag (None = no cached IV):\n", o.groupby(o.ok.astype(str)).r.agg(["size", "mean", lambda x: (x > 0).mean()]).round(3).to_string())
print(f"SPY {100 * ((spy.iloc[-1] / spy.iloc[0]) ** (365.25 / (spy.index[-1] - spy.index[0]).days) - 1):.1f}%")
for lab, sel, rk in (("all, rule-ranked", lambda ok: 1, True), ("IV-not-lower first", lambda ok: 1, True), ("IV not lower only", lambda ok: ok, True)):
    q = [x if "first" in lab else (*x[:2], x[2] + 3 * bool(ok), *x[3:]) for ok, x in tr if sel(ok)]
    for N in (3, 5):
        r = [sim(q, N, .002, spy, pk, rk) for pk in (False, True)]
        print(f"{lab:<20} N={N} trades {r[0][0]:>3}  cash idle {r[0][1]:5.1f}% {r[0][2]:4.0f}%   idle in SPY {r[1][1]:5.1f}% {r[1][2]:4.0f}%")
