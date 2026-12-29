"""Usage: PYTHONPATH=<midas6 main>/backend four_pct_addon.py YAHOO_DIR STOCK_DIR
The live 4% rule (swing_scanner.scan + 'pullback10': close <= 97% of the signal close within 10 sessions, buy next open, +20% limit or 21 sessions)
on the scanner's own fixed 'ST' list, 2005-2026, filtered by the previous day's range on the day before the buy.
NOT the live universe: the point-in-time top 100 needs Midas6's database. ST is today's survivors, so levels are too good; compare rows, not levels.
Sleeve: 5 slots, 20% each, idle cash in T-bills, 0.05% per side. Filters fixed before the run. Tune = 2005-2015, held back = 2016-2026."""
import sys, json, numpy as np, pandas as pd
from pathlib import Path
from swing_scanner import scan
Y, D = map(Path, sys.argv[1:3]); C = .0005
def load(p):
    r = json.load(open(p))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    i = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=i); a = r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
    d = d.mul(pd.Series(a, i) / d.close, axis=0); return d.dropna()[lambda x: ~x.index.duplicated()]
state = lambda d: pd.Series(np.where(d.close < d.low.shift(1), "below", np.where(d.close > d.high.shift(1), "above", "inside")), d.index)
Q = state(load(Y / "a_QQQ.json")); rows = []; PX = {}
for p in sorted(D.glob("*.json")):
    d = load(p); t = p.stem; PX[t] = d.close; st = state(d); o, h, c = d.open.values, d.high.values, d.close.values; n = len(c) - 1
    if n < 300: continue
    for day, _, k, *_ in scan(t, d.close, n - 260):
        s = d.index.get_loc(pd.Timestamp(day)); j = next((j for j in range(s + 1, min(s + 11, n)) if c[j] <= .97 * c[s]), None)
        if j is None or j + 21 > n: continue
        e = o[j + 1]; hit = np.flatnonzero(h[j + 1:j + 22] >= 1.2 * e); x = j + 1 + hit[0] if hit.size else j + 21
        px = max(1.2 * e, o[x]) if hit.size and x > j + 1 else 1.2 * e if hit.size else c[x]
        rows.append((d.index[j + 1], d.index[x], t, px / e * (1 - C) ** 2 - 1, e, px, st.iloc[j], st.iloc[s], Q.get(d.index[j], "inside")))
R = pd.DataFrame(rows, columns=["buy", "sell", "t", "ret", "e", "px", "stock", "signal", "qqq"]).drop_duplicates(["t", "buy"]).sort_values(["buy", "t"]); R = R[R.buy >= "2005"]
cal = load(Y / "a_SPY.json")["2005":].index; rf = (load(Y / "a_IRX.json").close / 25200).reindex(cal, method="ffill").values; I = {d: i for i, d in enumerate(cal)}
PXA = pd.DataFrame(PX).reindex(cal).ffill()
def sleeve(R):
    r = rf.copy(); free = [0] * 5; inv = np.zeros(len(cal)); used = 0
    for x in R.itertuples():
        a, b = I[x.buy], I[x.sell]; s = next((i for i in range(5) if free[i] < a), None)
        if s is None or any(z == x.t for z in ()): continue
        free[s] = b; used += 1; path = PXA[x.t].values[a:b + 1].copy(); path[-1] = x.px; v = np.r_[x.e * (1 + C), path]; v[-1] *= 1 - C
        r[a:b + 1] += .2 * (np.diff(v) / v[:-1] - rf[a:b + 1]); inv[a:b + 1] += .2
    return pd.Series(r, cal), used
W = {"tune": slice("2005", "2015"), "held": slice("2016", None)}
def row(m):
    x = R[m]; r, used = sleeve(x); o = {}
    for n, w in W.items():
        g = x.set_index("buy").ret[w]; z = r[w]; f = pd.Series(rf, cal)[w]; e = (1 + z).cumprod()
        o |= {f"{n} trades": len(g), f"{n} avg%": 100 * g.mean(), f"{n} CAGR": 100 * (e.iloc[-1] ** (252 / len(z)) - 1), f"{n} Sh": (z - f).mean() / (z - f).std() * 252 ** .5, f"{n} DD": 100 * (e / e.cummax() - 1).min()}
    return o
F = {"plain 4% rule": R.ret == R.ret}
for col, nm in (("stock", "stock closed {} its prior range before the buy"), ("signal", "signal day closed {} the prior range"), ("qqq", "QQQ closed {} its prior range before the buy")):
    for s in ("below", "above", "inside"):
        F[f"only if {nm.format(s)}"] = R[col] == s; F[f"skip if {nm.format(s)}"] = R[col] != s
T = pd.DataFrame({k: row(m) for k, m in F.items() if m.sum() >= 20}).T; b = T.iloc[0]
print(T.round(2).to_string()); ok = [k for k in T.index[1:] if all(T.loc[k, c] > b[c] for c in ("tune CAGR", "tune Sh", "held CAGR", "held Sh"))]
print("\nbeat the plain rule on CAGR and Sharpe in both periods:", ok); rng = np.random.default_rng(0)
for k in ok:
    m = F[k].values; z = []
    for _ in range(300): a = row(rng.permutation(m)); z.append([a[c] for c in ("tune CAGR", "tune Sh", "held CAGR", "held Sh")])
    act = np.array([T.loc[k, c] for c in ("tune CAGR", "tune Sh", "held CAGR", "held Sh")]); z = np.array(z); print(k, "| random filters of the same size at least as good, each %:", (100 * (z >= act).mean(0)).round(1), "all four at once: %.1f" % (100 * (z >= act).all(1).mean()))
