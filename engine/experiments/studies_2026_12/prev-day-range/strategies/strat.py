"""Usage: strat.py YAHOO_DIR FIVE_MIN_DIR"""
import json, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from long_sample_check import table, TIMES
Y, F = Path(sys.argv[1]), Path(sys.argv[2]); COST = .0002

def load(s):
    r = json.load(open(Y / f"a_{s}.json"))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    i = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=i)
    d["adj"] = r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
    return d.dropna()[lambda x: ~x.index.duplicated()]

irx = load("IRX").close / 100 / 252
def rf(ix): return irx.reindex(ix, method="ffill").fillna(0)

def stats(r, a, b, pos=None):
    r = r[a:b]; f = rf(r.index); e = r - f; eq = (1 + r).cumprod(); yrs = len(r) / 252
    return {"CAGR%": 100 * (eq.iloc[-1] ** (1 / yrs) - 1), "Sharpe": e.mean() / e.std() * 252 ** .5, "vol%": 100 * r.std() * 252 ** .5,
            "maxDD%": 100 * (eq / eq.cummax().clip(lower=1) - 1).min(), "in_mkt%": 100 * pos[a:b].mean() if pos is not None else np.nan}

def run(d, want):
    """want = desired position decided at close t; traded at the open of t+1."""
    pos = want.astype(float).shift(1).fillna(0); old = pos.shift(1).fillna(0)
    ao = d.open * d.adj / d.close; on = ao / d.adj.shift(1) - 1; intr = d.adj / ao - 1; f = rf(d.index)
    r = (1 + old * on.fillna(0)) * (1 + pos * intr) * (1 - COST * (pos - old).abs()) - 1 + (1 - pos) * f
    return r, pos

def machine(enter, leave, start=0, maxhold=None):
    out, p, h = np.zeros(len(enter)), start, 0
    for i, (e, x) in enumerate(zip(enter.values, leave.values)):
        if p:
            h += 1
            if x or (maxhold and h >= maxhold): p = 0
        elif e: p, h = 1, 0
        out[i] = p
    return pd.Series(out, enter.index)

def daily(d):
    c, ma = d.close, d.close.rolling(200).mean()
    H = {n: d.high.rolling(n).max().shift(1) for n in (1, 2, 3, 5, 10, 20)}
    L = {n: d.low.rolling(n).min().shift(1) for n in H}
    v = {}
    for n in H:
        for m in H: v[("breakout", f"buy>{n}d high, exit<{m}d low")] = machine(c > H[n], c < L[m])
        v[("defensive", f"{n}d")] = machine(c > H[n], (c < L[n]) & (c < ma), 1)
        if n < 20:
            for flt in (0, 1):
                e = (c < L[n]) & ((c > ma) if flt else True)
                v[("dip", f"<{n}d low, exit>prior high, 200d={flt}")] = machine(e, c > H[1])
                v[("dip", f"<{n}d low, 5 days, 200d={flt}")] = machine(e, pd.Series(False, c.index), 0, 5)
    return v

def report(name, res, bench, T, V):
    """res: {(family,label):(ret,pos)}"""
    t = pd.DataFrame({k: {**{"tune_" + a: b for a, b in stats(r, *T, p).items()}, **{"held_" + a: b for a, b in stats(r, *V, p).items()}}
                      for k, (r, p) in res.items()}).T
    b, bv = stats(bench, *T), stats(bench, *V)
    print(f"\n##### {name}: {len(t)} variants. tune {T}, held back {V}")
    print("benchmark tune", {k: round(x, 2) for k, x in b.items()}, "\nbenchmark held", {k: round(x, 2) for k, x in bv.items()})
    print("variants beating benchmark Sharpe: tune", int((t["tune_Sharpe"] > b["Sharpe"]).sum()), "held", int((t["held_Sharpe"] > bv["Sharpe"]).sum()),
          "| beating CAGR held", int((t["held_CAGR%"] > bv["CAGR%"]).sum()), "| tune/held Sharpe rank corr %.2f" % t["tune_Sharpe"].rank().corr(t["held_Sharpe"].rank()))
    w = t.sort_values("tune_Sharpe", ascending=False).groupby(level=0).head(1)
    print("WINNERS (picked on tune)\n", w.round(2).T.to_string()); print("all\n", t[["tune_CAGR%", "tune_Sharpe", "held_CAGR%", "held_Sharpe", "held_maxDD%"]].round(2).to_string())
    rng = np.random.default_rng(0)
    for k in w.index:
        x = pd.concat([res[k][0], bench], axis=1).dropna()[V[0]:V[1]]; x = x.sub(rf(x.index), axis=0).values; n = len(x); bl = 21
        ds = []
        for _ in range(2000):
            j = (rng.integers(0, n, n // bl)[:, None] + np.arange(bl)).ravel() % n; z = x[j]; s = z.mean(0) / z.std(0) * 252 ** .5; ds.append(s[0] - s[1])
        print(k, "held-back Sharpe minus benchmark, 95%% range %.2f to %.2f, chance better %.0f%%" % (*np.percentile(ds, [2.5, 97.5]), 100 * np.mean(np.array(ds) > 0)))
    return list(w.index)

def main():
    T, V = ("2000-01-01", "2013-12-31"), ("2014-01-01", "2026-12-24")
    q = load("QQQ"); bh = q.adj.pct_change().fillna(0)
    win = report("DAILY QQQ", {k: run(q, w) for k, w in daily(q).items()}, bh, T, V)
    print("\nwinners unchanged on other funds, held-back years")
    for s in ("SPY", "IWM", "DIA"):
        d = load(s); v = daily(d); b = stats(d.adj.pct_change().fillna(0), *V); print(s, "hold", {k: round(b[k], 2) for k in ("CAGR%", "Sharpe", "maxDD%")})
        for k in win: r, p = run(d, v[k]); x = stats(r, *V, p); print("   ", k, {a: round(x[a], 2) for a in ("CAGR%", "Sharpe", "maxDD%")})
    # intraday
    full = pd.concat([table(F / "QQQ_5min.csv"), table(F / "TQQQ_5min_new.csv", 3)], ignore_index=True)
    ix = q["2016-01-04":"2026-10-05"].index; res = {}
    for t in TIMES:
        g = full[full.t == t].set_index("day").reindex(ix); up, dn = g.state == "broke high, holding above", g.state == "broke low, holding below"
        fu, fd = g.state == "broke high, back inside", g.state == "broke low, back inside"
        sig = {"long above": up * 1., "long above/short below": up * 1. - dn * 1., "long failed low break": fd * 1., "fade failed breaks": fd * 1. - fu * 1., "long if inside": (g.state == "stayed inside") * 1.}
        rest = g.rest.fillna(0)
        for n, s in sig.items(): res[("intraday", f"{t} {n}")] = (s * rest - 2 * COST * s.abs() + rf(ix), s.abs())
        res[("overlay", f"{t} out if below")] = ((1 + bh.reindex(ix)) / (1 + rest * dn) - 1 - 2 * COST * dn, 1. - dn)
    report("INTRADAY QQQ", res, bh.reindex(ix), ("2016-01-05", "2020-12-31"), ("2021-01-01", "2026-10-05"))
if __name__ == "__main__": main()
