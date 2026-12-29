"""Usage: PYTHONPATH=<midas6 main> wheel_addon.py YAHOO_DIR CHAIN_DIR MIDAS6_DIR"""
import sys, types, duckdb, numpy as np, pandas as pd, json
from pathlib import Path
from engine import vol
from engine.config import Config
from engine.backtest import pick
from engine.experiments import wheel as W
Y, C, M = map(Path, sys.argv[1:4]); import os; START, END = os.environ.get("WSTART", "2020-03-02"), os.environ.get("WEND", "2025-12-12")
def load(s):
    r = json.load(open(Y / f"a_{s}.json"))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    i = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)
    d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=i); d["adj"] = r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
    return d.dropna()[lambda x: ~x.index.duplicated()]
q, spy, irx = load("QQQ")[:END], load("SPY")[:END], load("IRX").close / 100
S = q.close[START:]; sess = list(S.index)
con = duckdb.connect(); con.register("px", S.rename("s").rename_axis("d").reset_index())
ch = con.sql(f"""select c.date::date d, c.expiration::date expiration, upper(c.type[1]) as right, c.strike, c.bid, c.ask from read_parquet('{C}/options_20*.parquet') c join px on c.date::date=px.d::date
 where c.expiration::date-c.date::date between 0 and 15 and c.strike between px.s*.75 and px.s*1.25""").df()
ch["d"], ch["expiration"] = pd.to_datetime(ch.d), pd.to_datetime(ch.expiration); ch = ch.drop_duplicates(["d", "expiration", "right", "strike"])
class T:
    close, splits, divs = S, {}, {}
    def __init__(s): s.g = {k: v for k, v in ch.groupby(["d", "right"])}; s._s = {}; s.q = ch.set_index(["d", "right", "strike", "expiration"])[["bid", "ask"]].sort_index()
    def surface(s, d, right, rate):
        if (d, right) not in s._s:
            g = s.g.get((d, right))
            if g is not None:
                g = g[(g.expiration > d) & (g.bid > 0) & (g.ask >= g.bid)].copy(); spot = S[d]; g["dte"] = (g.expiration - d).dt.days; g["T"] = g.dte / 365
                mid = (g.bid + g.ask) / 2; g["iv"] = vol.implied_vol(mid, spot, g.strike, g["T"], right, rate); g["delta"] = vol.bs_delta(spot, g.strike, g["T"], g.iv.fillna(.3), right, rate); g["spot"] = spot; g = g.dropna(subset=["iv"]).reset_index(drop=True)
            s._s[(d, right)] = g
        return s._s[(d, right)]
    def quote(s, d, right, k, e):
        try: r = s.q.loc[(d, right, k, e)]; return float(r.bid), float(r.ask)
        except KeyError: return None
bt = types.SimpleNamespace(t={"QQQ": T()}, sessions=sess, rate=irx.reindex(S.index, method="ffill").to_dict(), cfg=Config())
ema = lambda s, n: s.ewm(span=n, adjust=False, min_periods=n).mean()
def call_signal(b, c, m):                                              # copied from engine/live/wheel_live.py
    r, rm = c.pct_change(), m.pct_change().reindex(c.index); beta = (r.rolling(60).cov(rm) / rm.rolling(60).var()).shift(1); resid = r - beta * rm
    eq = np.log((1 + resid).clip(lower=1e-6)).fillna(0.0).cumsum(); dd = np.exp(eq - eq.rolling(60).max()) - 1
    risk = np.sqrt(ema(resid.clip(upper=0) ** 2, 14)) + (-dd).clip(lower=0) * .10
    srt = ema((ema(resid, 14) / risk).where(risk > 1e-8, 0.0).where(risk.notna()), 3); return (c < ema(c, 50)) & (srt < 0) & (b.close < b.open)
calls = call_signal(q, q.adj, spy.adj)
ev = pd.to_datetime(pd.read_csv(os.environ.get("WEARN", M / "backend/_megacap_earn.csv")).report_date); ev = np.sort(pd.concat([ev, ev + pd.Timedelta(days=1)]).values)
ix = q.index; blk = pd.Series(np.searchsorted(ev, (ix + pd.Timedelta(days=10)).values, "right") > np.searchsorted(ev, ix.values, "right"), ix); ok = ~blk
below, above = q.close < q.low.shift(1), q.close > q.high.shift(1); inside = ~(below | above)
def go(calls=calls, puts=ok, roll=True, pd_=.20, **k):
    return W.wheel(bt, "QQQ", calls, roll, pd_=pd_, dte=7, exp_same=True, cd=.5, cap=1e6, puts=puts, fill=.5, **k)
def D(m, x, y=.20): return pd.Series(np.where(m, x, y), ix)
V = {"puts only after close below prior low": lambda b, a, i: dict(puts=ok & b), "no puts after close below": lambda b, a, i: dict(puts=ok & ~b), "no puts after close above": lambda b, a, i: dict(puts=ok & ~a),
     "puts only after inside": lambda b, a, i: dict(puts=ok & i), "0.30 delta after below": lambda b, a, i: dict(pd_=D(b, .30)), "0.12 delta after below": lambda b, a, i: dict(pd_=D(b, .12)),
     "0.30 delta after above": lambda b, a, i: dict(pd_=D(a, .30)), "0.12 delta after above": lambda b, a, i: dict(pd_=D(a, .12)), "calls only after below": lambda b, a, i: dict(calls=calls & b),
     "no calls after below": lambda b, a, i: dict(calls=calls & ~b), "roll only after below": lambda b, a, i: dict(roll=b), "wait if below at the sale": lambda b, a, i: dict(pcancel=b.shift(-1, fill_value=False)), "wait if above at the sale": lambda b, a, i: dict(pcancel=a.shift(-1, fill_value=False))}
def st(e, a, b):
    e = e[a:b]; r = e.pct_change().dropna(); return 100 * ((e.iloc[-1] / e.iloc[0]) ** (252 / len(r)) - 1), r.mean() / r.std() * 252 ** .5, 100 * (e / e.cummax() - 1).min()
P = {"tune": (None, "2022-12-30"), "held": ("2022-12-30", END), "all": (None, END)}
def row(e): return {f"{p} {n}": x for p, w in P.items() for n, x in zip(("CAGR", "Sh", "DD"), st(e, *w))}
if __name__ == "__main__":
    base, lg = go(); sv = pd.read_csv(M / "backend/_wheel_equity.csv", index_col=0, parse_dates=True).wheel[:END]
    j = pd.concat([base.pct_change(), sv.pct_change()], axis=1).dropna(); print("replay vs saved wheel: daily return correlation %.3f" % j.corr().iloc[0, 1])
    R = {"SAVED wheel file": row(sv), "hold QQQ": row(q.adj.reindex(S.index)), "BASE replay": row(base)}; E = {}
    for n, f in V.items(): E[n], _ = go(**f(below, above, inside)); R[n] = row(E[n])
    t = pd.DataFrame(R).T; print(t.round(2).to_string()); b = t.loc["BASE replay"]
    t["pass"] = (t["tune CAGR"] > b["tune CAGR"]) & (t["tune Sh"] > b["tune Sh"]) & (t["held CAGR"] > b["held CAGR"]) & (t["held Sh"] > b["held Sh"])
    print("beat base on CAGR and Sharpe in both periods:", [x for x in t.index[t["pass"]] if x in V])
    print("beat base in tune only:", [x for x in V if t.loc[x, "tune CAGR"] > b["tune CAGR"] and t.loc[x, "tune Sh"] > b["tune Sh"]])
    rng = np.random.default_rng(0); L = len(sess)
    test = [x for x in V if t.loc[x, "pass"]] or [max(V, key=lambda x: t.loc[x, "tune Sh"])]
    for n in test:
        sh = []
        for k in rng.integers(20, L - 20, 100):
            r = lambda s: pd.Series(np.r_[s.values[:-L], np.roll(s.values[-L:], k)], ix)
            sh.append([st(go(**V[n](r(below), r(above), r(inside)))[0], *P[p])[m] for p in ("tune", "held") for m in (0, 1)])
        sh = np.array(sh); act = t.loc[n, ["tune CAGR", "tune Sh", "held CAGR", "held Sh"]].values.astype(float)
        print(f"{n}: share of 100 shifted copies at least as good: tune CAGR/Sharpe, held CAGR/Sharpe =", (100 * (sh >= act).mean(0)).round(), "| median copy", np.median(sh, 0).round(2))
    pd.DataFrame({"base": base, **E}).to_csv(Path(__file__).parent / "equity.csv")
