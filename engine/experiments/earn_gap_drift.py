"""Survivorship-free re-test of the mega_shock_followup lead: a stock that closes >= 8% up on its earnings reaction
day keeps outperforming for ~2 weeks (21 of today's mega caps: x10 +2.7%, t 3.1). Universe: earn_premium.prices()
(Polygon grouped panel, delisted included, 20-session median dollar volume >= $20M, price >= $5). Reaction day as in
earn_premium (report date if BeforeMarket, else the next session). Excess = stock fwd return after the reaction close
minus SPY (and IWM). Size tier = rank of dollar volume across the universe on the reaction day. Placebo: 4-8% up and
<= -8% down reactions. Book: buy at the reaction close (or one session later), hold HOLD sessions, equal weight, COST
per side, cash when none; vs SPY. Settings fixed before looking.
  deck-stack exec backend -- python -m engine.experiments.earn_gap_drift"""
import numpy as np
import pandas as pd

from engine.experiments.earn_premium import MINDV, prices, reports
from engine.metrics import stats

MOVE, HOLD, COST, NS = 0.08, 10, 0.001, (1, 5, 10, 20)


def tstat(x):
    x = x.dropna()
    return x.mean() / x.std() * len(x) ** .5 if len(x) > 2 else np.nan


def main():
    p = prices()
    cc = p.pivot(index="date", columns="ticker", values="close").sort_index()
    dv = p.pivot(index="date", columns="ticker", values="dvol").reindex_like(cc)
    sess, C, Cf = cc.index, cc.values, cc.ffill().values
    rank = dv.rank(axis=1, ascending=False)
    e = reports(list(cc.columns))
    i = sess.searchsorted(e.report_date)
    e["r"] = np.where(e["when"].eq("BeforeMarket"), i, i + 1)
    e = e[(e.r >= 1) & (e.r < len(sess) - 1)].copy()
    col = cc.columns.get_indexer(e.ticker)
    e["date"], e["px"] = sess[e.r], C[e.r, col]
    e["ret"] = e.px / C[e.r - 1, col] - 1
    e["dv"], e["rank"] = dv.values[e.r - 1, col], rank.values[e.r - 1, col]
    e = e[(e.dv >= MINDV) & (C[e.r - 1, col] >= 5)].dropna(subset=["ret"])
    e = e[e.ret.abs() < 1].drop_duplicates(["ticker", "date"])
    for n in NS:
        j = np.minimum(e.r + n, len(sess) - 1)
        f = Cf[j, cc.columns.get_indexer(e.ticker)] / e.px - 1   # delisted inside the window: its last close, not NaN
        f[(e.r + n >= len(sess)).values] = np.nan
        for b in ("SPY", "IWM"):
            m = cc[b].values
            e[f"{b}{n}"] = f - (m[j] / m[e.r] - 1)
        e[f"f{n}"] = f
    e = e[e.f20.abs() < 1]                                         # split inside the window (panel drops most)
    e["x"] = e.SPY10
    print(f"{cc.shape[1]} tickers, {len(e)} reactions {e.date.min().date()}..{e.date.max().date()}")

    def row(name, s):
        print(f"  {name:24s} n {len(s):5d}  " + "  ".join(f"x{n} {s[f'SPY{n}'].mean()*100:+5.2f} (t {tstat(s[f'SPY{n}']):+4.1f})" for n in NS)
              + f"  x10 vs IWM {s.IWM10.mean()*100:+5.2f}  med x10 {s.x.median()*100:+5.2f}  win {(s.x > 0).mean()*100:3.0f}%")

    up, yr = e.ret >= MOVE, e.date.dt.year
    print("excess vs SPY after the reaction close (%), t per event (overlap: optimistic)")
    for name, m in [("all reactions", e.ret.notna()), ("up >= 8%", up), ("up 4-8% (placebo)", (e.ret >= .04) & ~up),
                    ("flat -4..4%", e.ret.abs() < .04), ("down <= -8%", e.ret <= -MOVE), ("up >= 15%", e.ret >= .15),
                    ("up >= 8% top 100", up & (e["rank"] <= 100)), ("up >= 8% top 101-500", up & e["rank"].between(101, 500)),
                    ("up >= 8% rest", up & (e["rank"] > 500)), ("up >= 8% 2017-21", up & (yr <= 2021)),
                    ("up >= 8% 2022+", up & (yr >= 2022)), ("top 100 2017-21", up & (e["rank"] <= 100) & (yr <= 2021)),
                    ("top 100 2022+", up & (e["rank"] <= 100) & (yr >= 2022))]:
        row(name, e[m])
    u = e[up]
    print("  up >= 8% x10 by year: " + "  ".join(f"{y} {g.x.mean()*100:+.1f} (n {len(g)})" for y, g in u.groupby(u.date.dt.year)))
    print("  up >= 8% x10 by move bucket: " + "  ".join(
        f"{lo:.0%}+ {g.x.mean()*100:+.2f} (t {tstat(g.x):+.1f}, n {len(g)})"
        for lo, g in u.groupby(pd.cut(u.ret, [.08, .12, .2, .3, 1], labels=[.08, .12, .2, .3]), observed=True)))
    # daily-clustered t: average the events of each reaction date first (removes same-day crowding)
    d = u.groupby("date").x.mean()
    print(f"  date-clustered x10 t {tstat(d):+.1f} over {len(d)} dates")
    for lab, m in (("all", up), ("top 500", up & (e["rank"] <= 500))):
        for lag in (0, 1):
            book(cc, e[m], lag, f"up>=8% {lab} lag {lag}")


def book(cc, ev, lag, name):
    dr = cc.pct_change(fill_method=None)
    w = pd.DataFrame(0.0, index=cc.index, columns=cc.columns)
    for tk, r in zip(ev.ticker, ev.r):
        w.iloc[r + 1 + lag:r + 1 + lag + HOLD, w.columns.get_loc(tk)] = 1.0
    n = w.sum(1)
    r = (w * dr.fillna(0)).sum(1) / n.replace(0, np.nan)
    turn = (w.diff().abs().sum(1) / n.replace(0, np.nan).combine(n.shift(), max)).fillna(0)
    r = (r - COST * turn).fillna(0)
    spy = dr["SPY"].fillna(0)
    out = []
    for lab, sl in (("all", slice(None)), ("2017-21", slice(None, "2021")), ("2022+", slice("2022", None))):
        s, x, b = (stats((1 + v[sl]).cumprod()) for v in (r, r - spy * (n > 0), spy))
        out.append(f"{lab} {s['cagr']*100:+.1f}%/{s['sharpe']:.2f}/{s['max_dd']*100:.0f}% (ex SPY {x['cagr']*100:+.1f}%/{x['sharpe']:.2f}; SPY {b['sharpe']:.2f})")
    print(f"  book {name:22s} in mkt {(n > 0).mean()*100:3.0f}% names {n[n > 0].mean():4.1f}  " + "  ".join(out))


if __name__ == "__main__":
    main()
