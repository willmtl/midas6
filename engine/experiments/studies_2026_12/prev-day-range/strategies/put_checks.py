"""Usage: put_checks.py YAHOO_DIR FIVE_MIN_DIR CHAIN_DIR TICKER -- stress tests of the surviving rule: sell the ~7-day 16-delta put the day after a close below the prior day's low."""
import sys, duckdb, numpy as np, pandas as pd
from strat import load, rf, stats
tk = sys.argv[4]; q = load(tk)["2010-12-01":"2025-12-15"]; c, H, L = q.close, q.high.shift(1), q.low.shift(1); FEE = .0065
st = pd.Series(np.where(c < L, "below", np.where(c > H, "above", "inside")), q.index).shift(1)
con = duckdb.connect(); con.register("px", q.reset_index(names="d")[["d", "close"]])
o = con.sql(f"""select c.date::date d, c.expiration::date e, c.strike k, min(c.bid) bid, max(c.ask) ask, min(abs(c.delta)) dl from read_parquet('{sys.argv[3]}/options_20[12]*.parquet') c
 join px on c.date::date=px.d::date where c.type='put' and c.ask>0 and c.strike between px.close*.85 and px.close*1.02 and c.expiration::date-c.date::date between 0 and 16 group by all""").df() if False else con.sql(f"""select c.date::date d, c.expiration::date e, c.strike k, c.bid, c.ask, abs(c.delta) dl from read_parquet('{sys.argv[3]}/options_20[12]*.parquet') c
 join px on c.date::date=px.d::date where c.type='put' and c.ask>0 and c.strike between px.close*.8 and px.close*1.02 and c.expiration::date-c.date::date between 0 and 16""").df()
o["d"], o["e"] = pd.to_datetime(o.d), pd.to_datetime(o.e); o = o.drop_duplicates(["d", "e", "k"]); o["dte"] = (o.e - o.d).dt.days
marks = o.set_index(["e", "k", "d"]).sort_index(); marks = (marks.bid + marks.ask) / 2
x = o[(o.dte >= 4) & (o.bid > 0) & ((o.ask - o.bid) <= .1 + .25 * o.ask)]
start = "2011-03-23"; days = q[start:].index; f = rf(q.index).reindex(days).values; C = c.reindex(days).values
def pick(dte, dl):
    g = x[(x.dl > dl * .6) & (x.dl < dl * 1.4) & (x.dte <= {7: 11, 14: 16}[dte])].copy(); g["a"] = (g.dte - dte).abs(); g["b"] = (g.dl - dl).abs()
    return g.sort_values(["d", "a", "e", "b"]).drop_duplicates("d").set_index("d")
cache = {}
def path(p, slip):
    key = (p.name, p.e, p.k, slip)
    if key not in cache:
        i = days.get_loc(p.name); j = days.searchsorted(p.e, side="right") - 1
        m = marks.loc[(p.e, p.k)].reindex(days[i:j + 1]).ffill().values.copy(); pay = max(p.k - C[j], 0); m[-1] = pay + (.0002 * p.k if pay else 0)
        eq = 1 + (p.bid - slip - FEE - m) / p.k; cache[key] = (j, eq)
    return cache[key]
def sim(P, sig, slip=0.):
    r, pos, tr, i = f.copy(), np.zeros(len(days)), [], 0
    rec = P.to_dict("index")
    while i < len(days) - 1:
        d = days[i]
        if not sig[i] or d not in rec: i += 1; continue
        p = P.loc[d]
        if p.e > days[-1]: break
        j, eq = path(p, slip); r[i] = (1 + r[i]) * eq[0] - 1; r[i + 1:j + 1] += eq[1:] / eq[:-1] - 1; pos[i + 1:j + 1] = 1; tr.append((d, eq[-1] - 1)); i = j
    return pd.Series(r, days), pd.Series(pos, days), pd.Series(dict(tr))
def line(n, r, p, t):
    out = []
    for a, b in (("2011-03-24", "2018-12-31"), ("2019-01-01", "2025-12-15")):
        s = stats(r, a, b, p); wk = (1 + r[a:b]).resample("W").prod() - 1; fw = (1 + rf(r[a:b].index)).resample("W").prod() - 1; e = wk - fw
        out.append(f"CAGR {s['CAGR%']:5.2f} Sharpe {s['Sharpe']:.2f} (weekly {e.mean()/e.std()*52**.5:.2f}) DD {s['maxDD%']:6.1f} trades/yr {len(t[a:b])/(len(r[a:b])/252):.0f}")
    print(f"{n:34s}| " + " | ".join(out))
bh = q.adj.pct_change().reindex(days); S = st.reindex(days).values; P = pick(7, .16)
print("=====", tk, "| tune 2011-2018 | held back 2019-2025"); line("hold " + tk, bh, bh * 0 + 1, pd.Series(dtype=float, index=pd.DatetimeIndex([])))
R = {}
for n in ("below", "above", "inside"): R[n] = sim(P, S == n); line(n, *R[n])
R["always"] = sim(P, np.ones(len(days), bool)); line("always", *R["always"])
for sl in (.01, .02, .05): line(f"below, fill ${sl} under the bid", *sim(P, S == "below", sl))
for dte, dl in ((7, .10), (7, .20), (7, .25), (7, .30), (14, .16), (14, .30)): line(f"below, {dte}d {dl}", *sim(pick(dte, dl), S == "below")); 
rng = np.random.default_rng(0); sh = lambda r, a, b: stats(r, a, b)["Sharpe"]; act = [sh(R["below"][0], *w) for w in (("2011-03-24", "2018-12-31"), ("2019-01-01", "2025-12-15"))]
b = S == "below"; pl = np.array([[sh(z, "2011-03-24", "2018-12-31"), sh(z, "2019-01-01", "2025-12-15")] for z in (sim(P, np.roll(b, k))[0] for k in rng.integers(20, len(b) - 20, 200))])
print("random timing with the same signal pattern: median Sharpe tune %.2f held %.2f; share at least as good as the real signal tune %.0f%% held %.0f%%" % (*np.median(pl, 0), *(100 * (pl >= act).mean(0))))
r = R["below"][0]; h = "2019-01-01"; e, m = (r - f)[h:], (bh - f)[h:]; beta = np.cov(e, m)[0, 1] / m.var(); al = e - beta * m; print("held: beta %.2f, alpha %.2f%%/yr, t %.2f" % (beta, 25200 * al.mean(), al.mean() / al.std() * len(al) ** .5))
print("by year, puts vs hold %"); y = pd.DataFrame({"puts": r, "always": R["always"][0], "hold": bh}); print(((1 + y).groupby(y.index.year).prod() * 100 - 100).round(1).T.to_string())
print("blends, held back (rebalanced daily)")
for w in (.25, .5, .75):
    s = stats(w * bh + (1 - w) * r, h, "2025-12-15"); print(f"  {int(w*100)}% {tk} / rest puts: CAGR {s['CAGR%']:.1f} Sharpe {s['Sharpe']:.2f} DD {s['maxDD%']:.1f}")
    s = stats(w * bh + (1 - w) * f, h, "2025-12-15"); print(f"  {int(w*100)}% {tk} / rest T-bills: CAGR {s['CAGR%']:.1f} Sharpe {s['Sharpe']:.2f} DD {s['maxDD%']:.1f}")
print("T-bill CAGR held %.2f" % (100 * (np.prod(1 + pd.Series(f, days)[h:]) ** (252 / len(days[days >= h])) - 1)))
