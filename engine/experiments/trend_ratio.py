#!/usr/bin/env python3
"""TREND ON RATIOS: does ETF/SPY trend, and does following that trend rotate into winners?

Synthetic series ETF/SPY (total-return closes). The four trend rules of trend_4way.py (TSMOM, SMA, Donchian, MACD)
run on the ratio; signal on the close, trade next close.
1. Per ETF switch: hold the ETF while its ratio trend is up, else SPY. Active return vs SPY = pos * (r_etf - r_spy),
   10 bps per switch (two legs). Parameter picked on pre-2021 information ratio, scored 2021+.
2. Rotation book: each day equal-weight every ETF whose ratio trend is up (SPY if none), 5 bps x turnover.
   Plus the classic relative-strength rank: top 3 by 126d ratio return, monthly.

Run in the backend container:
  deck-stack exec backend -- python -u engine/experiments/trend_ratio.py
"""
import os
import warnings
warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
import yfinance as yf

from trend_4way import RULES, stats

ETFS = ["XLB", "XLE", "XLF", "XLI", "XLK", "XLP", "XLU", "XLV", "XLY",
        "QQQ", "IWM", "EFA", "EEM", "TLT", "USO", "GLD", "SLV", "DBC"]
SPLIT = "2021-01-01"
COST = 0.0005


def active(pos, re, rs):
    return (pos * (re - rs) - pos.diff().abs().fillna(0) * 2 * COST)


def ir(a):
    return dict(act=a.mean() * 252, ir=a.mean() / a.std() * np.sqrt(252) if a.std() > 0 else 0.0)


if __name__ == "__main__":
    raw = yf.download(["SPY"] + ETFS, start="1993-01-01", progress=False, auto_adjust=False)
    px = raw["Adj Close"].ffill(limit=5)
    # RAW=1: signals on the split-adjusted price ratio without dividends (what a TradingView XLE/SPY chart shows);
    # P&L always uses total return
    spx = raw["Close"].ffill(limit=5) if os.environ.get("RAW") == "1" else px
    r = px.pct_change()
    rs = r["SPY"]

    # ---- 1. per-ETF switch, walk-forward
    rows = []
    sigs = {}
    for tk in ETFS:
        c = px[tk].dropna()
        ratio = spx[tk].reindex(c.index) / spx["SPY"].reindex(c.index)
        warm = ratio.index[260]
        re, rsp = r[tk].reindex(c.index), rs.reindex(c.index)
        for per, sl in (("pre", slice(warm, "2020-12-31")), ("post", slice(SPLIT, None))):
            rows.append(dict(tk=tk, ind="HOLD", p="-", per=per, inpos=1.0, **ir((re - rsp)[sl])))
        for ind, grid in RULES.items():
            for p, f in grid.items():
                pos = f(ratio).astype(float).shift(1).fillna(0)
                sigs[(tk, ind, p)] = pos
                a = active(pos, re, rsp)
                for per, sl in (("pre", slice(warm, "2020-12-31")), ("post", slice(SPLIT, None))):
                    rows.append(dict(tk=tk, ind=ind, p=p, per=per, inpos=pos[sl].mean(), **ir(a[sl])))
    df = pd.DataFrame(rows)
    out = []
    for (tk, ind), g in df.groupby(["tk", "ind"], sort=False):
        pre, post = g[g.per == "pre"].set_index("p"), g[g.per == "post"].set_index("p")
        best = pre.ir.idxmax()
        out.append(dict(tk=tk, ind=ind, p=best, pre_ir=pre.ir.max(), post_act=post.act[best], post_ir=post.ir[best],
                        inpos=post.inpos[best], grid_med_post_ir=post.ir.median(),
                        grid_med_full_ir=g.ir.median()))
    wf = pd.DataFrame(out)
    f2 = lambda x: f"{x:.2f}"
    print("=== 1. Switch ETF <-> SPY on ratio trend; active vs SPY (act = ann. excess return, ir = info ratio)")
    print("    param picked on pre-2021 IR, scored 2021+")
    print(wf.to_string(index=False, float_format=f2))
    print("\n=== Mean across ETFs")
    print(wf.groupby("ind", sort=False)[["pre_ir", "post_act", "post_ir", "grid_med_post_ir"]].mean()
          .to_string(float_format=f2))
    print("\n=== Share of ETFs where the walk-forward rule beats holding the ETF (2021+ IR)")
    h = wf[wf.ind == "HOLD"].set_index("tk").post_ir
    print(wf[wf.ind != "HOLD"].assign(win=lambda d: d.post_ir > d.tk.map(h))
          .groupby("ind", sort=False).win.mean().to_string(float_format=f2))

    # ---- 2. rotation books, every parameter
    re_all = r[ETFS]
    books = []

    def book(w, name, p):
        w = w.fillna(0)
        spy_w = 1 - w.sum(axis=1)
        ret = (w * re_all).sum(axis=1) + spy_w * rs
        turn = w.diff().abs().sum(axis=1) + spy_w.diff().abs()
        ret = (ret - turn * COST).loc["2007-01-01":]
        for per, sl in (("2007+", slice(None)), ("2021+", slice(SPLIT, None))):
            s, act = stats(ret[sl]), ir((ret - rs)[sl])
            books.append(dict(book=name, p=p, per=per, **s, act=act["act"], ir=act["ir"],
                              n_held=(w[sl] > 0).sum(axis=1).mean()))

    for per, sl in (("2007+", slice("2007-01-01", None)), ("2021+", slice(SPLIT, None))):
        books.append(dict(book="SPY", p="-", per=per, **stats(rs[sl]), act=0.0, ir=0.0, n_held=1))
    book(pd.DataFrame(1 / len(ETFS), index=re_all.index, columns=ETFS).where(re_all.notna()), "EQ_ALL", "-")
    for ind, grid in RULES.items():
        for p in grid:
            on = pd.DataFrame({tk: sigs[(tk, ind, p)] for tk in ETFS}).reindex(re_all.index).fillna(0)
            book(on.div(on.sum(axis=1).replace(0, np.nan), axis=0), ind, p)
    ratio_mom = (spx[ETFS].div(spx["SPY"], axis=0)).pct_change(126)
    month_end = ratio_mom.groupby(ratio_mom.index.to_period("M")).tail(1).index
    for k in (1, 3, 5):
        rank = ratio_mom.loc[month_end].rank(axis=1, ascending=False)
        w = (rank <= k).astype(float).div(k).reindex(re_all.index).ffill().shift(1)
        book(w, "RS_TOP", f"{k}")
        # same, but only names whose ratio is also trending up (126d ratio return > 0), rest in SPY
        w2 = ((rank <= k) & (ratio_mom.loc[month_end] > 0)).astype(float).div(k).reindex(re_all.index).ffill().shift(1)
        book(w2, "RS_TOP+abs", f"{k}")
    bk = pd.DataFrame(books)
    print("\n=== 2. Rotation books (equal-weight ETFs whose ratio trend is up, rest SPY); 2007+ and 2021+")
    print(bk.pivot_table(index=["book", "p"], columns="per", values=["cagr", "sharpe", "mdd", "act", "ir"], sort=False)
          .to_string(float_format=f2))
