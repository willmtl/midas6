#!/usr/bin/env python3
"""BUYBACK BLACKOUT TIMING on the index (goal: "explore it until you find a way to trade it").
Companies stop buying back in the weeks before earnings; when most buyback dollars are out of blackout, the corporate bid
should support SPY. Per session t: open share = 1 - (buyback $ of companies in blackout) / (buyback $ of active companies).
Company blackout: sessions [r - BL, r] around each report (r = react day from buyback_window.py), window open after r.
Buyback $ = pb x mcap from the latest panel row (_bb/buyback_panel.csv) on or before the report. Active = a report within
70 sessions either side. Signal at close t (report dates are scheduled ahead) -> SPY / QQQ return close t to close t+1.
Grid BL 15/25/35 x threshold (open share above its IS median / top tercile), long index or cash; IS 2017-2023, OOS 2024+.
Placebo: the same number of long days drawn at random (1000x). Run: deck-stack exec backend -- python -u buyback_blackout.py"""
import numpy as np, pandas as pd

src = open(__file__.replace("buyback_blackout.py", "buyback_window.py")).read()
exec(src[:src.index("ev = ev[ev.r < len(days)]") + len("ev = ev[ev.r < len(days)]")])  # panel, grouped closes C, events ev
rng = np.random.default_rng(0)

pan = d[["fd", "t", "pb", "mcap"]].dropna().sort_values("fd")
ev = pd.merge_asof(ev.sort_values("report_date"), pan, left_on="report_date", right_on="fd", by="t").dropna(subset=["pb"])
ev["w"] = (ev.pb * ev.mcap).clip(lower=0)
print(f"events with buyback $: {len(ev)}, companies {ev.t.nunique()}")

n = len(days)
idx = {}
for BL in (15, 25, 35):
    blk, act = np.zeros(n), np.zeros(n)
    for _, e in ev.iterrows():
        r, w = int(e.r), e.w
        blk[max(0, r - BL):r + 1] += w
        act[max(0, r - 70):min(n, r + 71)] += w   # overlapping reports double-count both sides equally
    idx[BL] = pd.Series(1 - blk / np.where(act > 0, act, np.nan), days)

px = {k: C[k] for k in ("SPY",)}
qqq = []
for f in sorted(glob.glob(os.path.join(E, "grouped", "*.parquet"))):
    g = pd.read_parquet(f, columns=["ticker", "close"])
    if len(g) >= 3000:
        v = g.loc[g.ticker == "QQQ", "close"]
        qqq.append((pd.Timestamp(os.path.basename(f)[:10]), v.iloc[0] if len(v) else np.nan))
px["QQQ"] = pd.Series(dict(qqq)).reindex(days)


def st(s):
    s = s.dropna()
    eq = (1 + s).cumprod()
    return f"CAGR {(eq.iloc[-1] ** (252 / len(s)) - 1) * 100:5.1f}% Sharpe {s.mean() / s.std() * 252 ** .5:4.2f} DD {((eq / eq.cummax()).min() - 1) * 100:5.1f}%"


for k, p in px.items():
    nxt = p.pct_change(fill_method=None).shift(-1)   # close t -> close t+1
    big = nxt.abs() > .25                              # split artifact guard
    nxt = nxt.where(~big)
    print(f"\n===== {k} =====  buy and hold IS {st(nxt[:'2023'])} | OOS {st(nxt['2024':])}")
    for BL, o in idx.items():
        o = o.reindex(nxt.index)
        print(f"  BL {BL}: open share IS median {o[:'2023'].median():.2f}, corr with next day {o.corr(nxt):+.3f}")
        q = pd.qcut(o[:'2023'], 5, labels=False, duplicates="drop")
        edges = o[:'2023'].quantile([.2, .4, .6, .8]).values
        qa = pd.Series(np.searchsorted(edges, o.values), o.index)
        for per, a, b in (("IS", None, "2023"), ("OOS", "2024", None)):
            x, qq = nxt[a:b], qa[a:b]
            m = x.groupby(qq).agg(["mean", "count"])
            print(f"    {per} next-day mean bp by open-share quintile (1 = most in blackout): "
                  + " ".join(f"q{int(i) + 1} {r['mean'] * 1e4:+.1f} (n {int(r['count'])})" for i, r in m.iterrows()))
        for thn, th in (("> IS median", o[:'2023'].median()), ("> IS top tercile", o[:'2023'].quantile(2 / 3))):
            on = o > th
            s = nxt.where(on, 0.0)
            line = f"    long when open share {thn}: "
            for per, a, b in (("IS", None, "2023"), ("OOS", "2024", None)):
                ss, xx, oo = s[a:b].dropna(), nxt[a:b].dropna(), on[a:b].reindex(nxt[a:b].dropna().index)
                sims = [xx.where(rng.permutation(oo.values), 0.0).mean() for _ in range(1000)]
                p_ = (np.array(sims) >= ss.mean()).mean()
                line += f"{per} {st(ss)} in {oo.mean():.0%} days, on-day mean {xx[oo].mean() * 1e4:+.1f}bp vs off {xx[~oo].mean() * 1e4:+.1f}bp, placebo p {p_:.2f} | "
            print(line)
pd.DataFrame(idx).to_csv(os.path.join(D, "blackout_open_share.csv"))
