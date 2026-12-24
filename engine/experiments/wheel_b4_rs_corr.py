"""Two add-ons to the final QQQ wheel (2020-03 to 2026-12, baseline as in wheel_roll_straddle_limit.py):
  rs    QQQ vs IWM relative strength (20/60/120-session return, read at the entry close): every 21 sessions buy a ~30 DTE
        QQQ call spread (0.50/0.25 delta, long at ask, short at bid) and an IWM put spread (same deltas) sized to the same
        initial dollar delta; held to expiry or the next entry (closed at bid/ask), marked at mid. Per trade (return on
        debit) and as an overlay spending 1-2% of equity per cycle on the wheel; vs QQQ spread alone, unconditional
        trades and the IWM-leads side.
  corr  CBOE implied correlation (COR1M/COR3M, S&P 500: Cboe has no Nasdaq one) 5-day change in the top decile/quintile
        of the prior 252 days: put size 0.5x / 0.75x on those days; vs the uniform-size line (lev 0.5-1.3) at matched
        max DD and matched mean exposure.
  deck-stack exec backend -- python -m engine.experiments.wheel_b4_rs_corr [rs] [corr]"""
import dataclasses
import sys

import numpy as np
import pandas as pd

from engine import tv
from engine.backtest import Backtest
from engine.config import Config
from engine.experiments import wheel as WH
from engine.live.tiebreak import spread, tied

LEVS = (0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3)


def tstat(x):
    x = np.asarray(x, float)
    return x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 1 else np.nan


def row(name, x):
    x = pd.Series(x, dtype=float).dropna()
    return f"{name:40s} n {len(x):3d} mean {x.mean() * 100:7.2f}% median {x.median() * 100:7.2f}% t {tstat(x):5.2f} hit {(x > 0).mean() * 100:5.1f}%"


def run_wheel(bt, lev=1.0):
    WH.pick = tied(lambda a, b: a if spread(a) <= spread(b) else b)
    blk = WH.earnings_block(pd.DatetimeIndex(bt.sessions))
    e, _ = WH.wheel(bt, "QQQ", WH.rules(bt, "QQQ")["down+intra"], True, pd_=0.20, dte=7, exp_same=True, cd=0.5, cap=1e6, puts=~blk, fill=0.5, lev=lev)
    idle = pd.Series(e.attrs["idle"])
    return e, (1 - idle / e).clip(lower=0).mean()


def fmt(e, x=None):
    s = WH.stats(e)
    return (f"CAGR {s['cagr'] * 100:6.2f} Sharpe {s['sharpe']:.2f} DD {s['max_dd'] * 100:6.1f} | 2020-22 {s['cagr 2020-22'] * 100:6.2f} "
            f"2023+ {s['cagr 2023+'] * 100:6.2f}" + (f" | exposure {x:.3f}" if x is not None else ""))


def frontier(bt):
    rows = []
    for lv in LEVS:
        e, x = run_wheel(bt, lv)
        s = WH.stats(e)
        rows.append(dict(lev=lv, cagr=s["cagr"], dd=-s["max_dd"], sharpe=s["sharpe"], x=x, e=e))
        print(f"  uniform lev {lv:.2f}: {fmt(e, x)}", flush=True)
    return pd.DataFrame(rows)


def edge(fr, e, x=None):
    s = WH.stats(e)
    at_dd = (lambda f: np.interp(-s["max_dd"], f.dd, f.cagr))(fr.sort_values("dd"))
    out = f"edge vs uniform at matched DD {(s['cagr'] - at_dd) * 100:+.2f}"
    if x is not None:
        out += f", at matched exposure {(s['cagr'] - (lambda f: np.interp(x, f.x, f.cagr))(fr.sort_values("x"))) * 100:+.2f}"
    return out


def leg(t, bt, d, right, dl=(0.50, 0.25), lo=21, hi=45):
    s = t.surface(d, right, bt.rate[d])
    if s is None:
        return None
    s = s[(s.dte >= lo) & (s.dte <= hi)]
    if s.empty:
        return None
    s = s[s.expiration == s.expiration.iloc[(s.dte - 30).abs().argmin()]]
    a = s.iloc[(s.delta.abs() - dl[0]).abs().argmin()]; b = s.iloc[(s.delta.abs() - dl[1]).abs().argmin()]
    if a.strike == b.strike:
        return None
    return dict(right=right, kl=a.strike, ks=b.strike, exp=a.expiration, debit=a.ask - b.bid, dd=(abs(a.delta) - abs(b.delta)) * a.spot)


def value(t, d, p, close=False):
    """Spread value on d: mid marks (close: long at bid, short at ask); intrinsic on/after expiry."""
    S = t.close[d]
    if d >= p["exp"]:
        iv = (lambda k: max(S - k, 0)) if p["right"] == "C" else (lambda k: max(k - S, 0))
        return iv(p["kl"]) - iv(p["ks"])
    ql, qs = t.quote(d, p["right"], p["kl"], p["exp"]), t.quote(d, p["right"], p["ks"], p["exp"])
    if ql is None or qs is None:
        return np.nan
    return (ql[0] - qs[1]) if close else (sum(ql) - sum(qs)) / 2


def rs_trades(bt):
    q, w = bt.t["QQQ"], bt.t["IWM"]
    sess = [d for d in bt.sessions if d in q.chain and d in w.chain]
    ent = sess[::21]
    trades = []
    for j, d in enumerate(ent):
        end = ent[j + 1] if j + 1 < len(ent) else sess[-1]
        pq, pw = leg(q, bt, d, "C"), leg(w, bt, d, "P")
        if pq is None or pw is None:
            continue
        nw = pq["dd"] / pw["dd"]                                   # IWM spreads per QQQ spread: equal initial dollar delta
        days = [x for x in sess if d <= x <= min(end, max(pq["exp"], pw["exp"]))]
        mk = lambda t, p: pd.Series({x: value(t, x, p, x == days[-1]) for x in days if x <= max(p["exp"], d)}).reindex(days).ffill()   # frozen after its expiry
        vq, vw = mk(q, pq), mk(w, pw)
        vq.iloc[0], vw.iloc[0] = pq["debit"], pw["debit"]          # paid at the entry close
        trades.append(dict(d=d, q=pq, w=pw, nw=nw, vq=vq, vw=vw,
                           rq=vq.iloc[-1] / pq["debit"] - 1, rw=vw.iloc[-1] / pw["debit"] - 1,
                           rp=(vq.iloc[-1] + nw * vw.iloc[-1]) / (pq["debit"] + nw * pw["debit"]) - 1))
    return trades


def overlay(base, trades, use, kind, f):
    """Wheel equity plus a sleeve that spends f of equity on each selected trade's debit; spread P&L marked daily."""
    r = base.pct_change().fillna(0)
    pnl = pd.Series(0.0, base.index)
    E = base.iloc[0]
    eq = {}
    tr = {t["d"]: t for t, u in zip(trades, use) if u}
    cur, units = None, 0.0
    for d in base.index:
        E *= 1 + r[d]
        if cur is not None and d in cur.index:
            E += units * (cur[d] - cur[prev])
            prev = d
            if d == cur.index[-1]:
                cur = None
        if d in tr:
            t = tr[d]
            cur = t["vq"] if kind == "q" else t["vq"] + t["nw"] * t["vw"].reindex(t["vq"].index).ffill()
            units, prev = f * E / cur.iloc[0], d
        eq[d] = E
    return pd.Series(eq)


def rs_test(bt, fr, base):
    trades = rs_trades(bt)
    print(f"\n== QQQ vs IWM relative strength: {len(trades)} entries every 21 sessions; mean debit QQQ spread "
          f"{np.mean([t['q']['debit'] / t['q']['kl'] for t in trades]) * 100:.2f}% of strike, IWM spreads per QQQ spread {np.mean([t['nw'] for t in trades]):.2f}")
    adj = {k: bt.t[k].ind.adj for k in ("QQQ", "IWM")}
    for L in (20, 60, 120):
        lead = np.array([adj["QQQ"].pct_change(L).get(t["d"], np.nan) > adj["IWM"].pct_change(L).get(t["d"], np.nan) for t in trades])
        print(f"-- lookback {L}: QQQ leads {lead.sum()} of {len(trades)}")
        for name, sel, col in (("pair, QQQ leads", lead, "rp"), ("QQQ call spread alone, QQQ leads", lead, "rq"),
                               ("IWM put spread alone, QQQ leads", lead, "rw"), ("pair, IWM leads", ~lead, "rp"),
                               ("QQQ call spread alone, IWM leads", ~lead, "rq")):
            x = pd.Series([t[col] for t, u in zip(trades, sel) if u], [t["d"] for t, u in zip(trades, sel) if u], dtype=float)
            print(row("  " + name, x), "| 2020-22", f"{x[:'2022'].mean() * 100:6.2f}%", "2023+", f"{x['2023':].mean() * 100:6.2f}%")
        for f in (0.01, 0.02):
            for name, sel, kind in (("pair, QQQ leads", lead, "p"), ("QQQ spread, QQQ leads", lead, "q")):
                e = overlay(base, trades, sel, kind, f)
                print(f"  wheel + {f:.0%} {name:24s}: {fmt(e)} | {edge(fr, e)}")
    for f in (0.01, 0.02):
        for name, kind in (("pair, always", "p"), ("QQQ spread, always", "q")):
            e = overlay(base, trades, [True] * len(trades), kind, f)
            print(f"  wheel + {f:.0%} {name:24s}: {fmt(e)} | {edge(fr, e)}")
    allr = lambda c: pd.Series([t[c] for t in trades], dtype=float)
    print(row("all entries: pair", allr("rp"))); print(row("all entries: QQQ call spread", allr("rq"))); print(row("all entries: IWM put spread", allr("rw")))


def corr_test(bt, fr):
    sess = pd.DatetimeIndex(bt.sessions)
    s = lambda sym: tv.bars(sym).close.pipe(lambda x: x.set_axis(x.index.normalize())).groupby(level=0).last()
    print("\n== implied correlation put sizing (flag: 5-day change in the top q of the prior 252 days)")
    for sym in ("CBOE:COR1M", "CBOE:COR3M"):
        c = s(sym)
        ch = c.diff(5)
        rk = ch.rolling(253, min_periods=126).apply(lambda x: (x[:-1] < x[-1]).mean(), raw=True).reindex(sess).ffill()
        for th in (0.9, 0.8):
            flag = rk >= th
            for k in (0.5, 0.75):
                e, x = run_wheel(bt, pd.Series(np.where(flag, k, 1.0), sess))
                print(f"  {sym} top {1 - th:.0%} days ({flag.mean() * 100:.0f}% of sessions) x{k}: {fmt(e, x)} | {edge(fr, e, x)}", flush=True)


def main():
    what = sys.argv[1:] or ["rs", "corr"]
    bt = Backtest(dataclasses.replace(Config(), universe=("SPY", "QQQ", "IWM")), "2020-03-02")
    print("uniform-size wheel line:")
    fr = frontier(bt)
    base = fr[fr.lev == 1.0].e.iloc[0]
    if "rs" in what:
        rs_test(bt, fr, base)
    if "corr" in what:
        corr_test(bt, fr)


if __name__ == "__main__":
    main()
