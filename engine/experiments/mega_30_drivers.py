"""What drives a mega-cap +30% in 60 sessions: the market, the sector, or the stock's own news?
Episodes = 60-session close-to-close gains >= 30% by $50B+ stocks (mega_news universe, 2017+, 2020 left out), the first
start in a run of overlapping windows, then the next one no earlier than 60 sessions later. Log return split into:
market = beta to SPY x SPY log return; sector = beta to the stock's sector ETF (the SPDR / SMH with the highest
252-session correlation before the start) x that ETF's SPY-residual log return; own = the rest. Betas from the 252
sessions before the start. Day concentration: share of the log gain made on earnings reaction days and on the 3 best
days. Control = the same split over every 60-session window of the same stocks (any outcome).
  deck-stack exec backend -- python -m engine.experiments.mega_30_drivers"""
import os
import argparse, datetime as dt
import numpy as np
import pandas as pd
from engine import data
from engine.run import OUT
from engine.experiments.auditor_scan import prices
from engine.experiments.mega_news import universe

H, GAIN = 60, 0.30
ETFS = ["XLK", "XLC", "XLY", "XLP", "XLE", "XLF", "XLV", "XLI", "XLB", "XLU", "XLRE", "SMH"]


def beta(y, x):
    return np.cov(y, x)[0, 1] / x.var() if x.var() > 0 else 0.0


def split(r, spy, etf, i):
    """market / sector / own log return over sessions i+1..i+H, betas from the 252 before i."""
    w, f = slice(i - 252, i), slice(i + 1, i + H + 1)
    best = max([e for e in ETFS if etf[e].iloc[i - 252:i + H + 1].notna().all()], key=lambda e: r.iloc[w].corr(etf[e].iloc[w]))
    resid = etf[best] - beta(etf[best].iloc[w], spy.iloc[w]) * spy          # sector move beyond the market
    bm = beta(r.iloc[w], spy.iloc[w])
    bs = beta((r - bm * spy).iloc[w], resid.iloc[w])
    tot, mk, sc = r.iloc[f].sum(), bm * spy.iloc[f].sum(), bs * resid.iloc[f].sum()
    return dict(total=tot, market=mk, sector=sc, own=tot - mk - sc, spy=spy.iloc[f].sum(), etf=best, beta=bm)


def main(start):
    uni = pd.concat([universe(y) for y in range(start, dt.date.today().year + 1)])
    px = {t: data.bars(t, f"{start - 2}-01-01").adj_close for t in ["SPY"] + ETFS}
    lr = pd.DataFrame(px).pipe(np.log).diff()
    eps, ctl = [], []
    for tk, g in uni.groupby("ticker"):
        try:
            b, er = prices(tk, start - 2), data.earnings(tk)
        except Exception as ex:
            print(tk, "skipped:", type(ex).__name__, ex)
            continue
        r = np.log(b.adj_close).diff().reindex(lr.index)
        if r.notna().sum() < 400:
            continue
        df = lr.assign(r=r).dropna(subset=["SPY", "r"])   # not all ETFs: XLC starts 2018-06 and would cut 2017-19
        react = {(b.index[b.index > pd.Timestamp(e.report_date)] if e.when == "AfterMarket"
                  else b.index[b.index >= pd.Timestamp(e.report_date)])[:1].min() for e in er.dropna(subset=["report_date"]).itertuples()}
        gain = np.exp(df.r.rolling(H).sum().shift(-H)) - 1          # close at i -> close at i+H
        ok = df.index.year.isin(g.year) & (df.index.year != 2020) & (np.arange(len(df)) >= 252)
        nxt = -1
        for i in np.flatnonzero(ok & gain.notna().to_numpy()):
            row = dict(ticker=tk, date=df.index[i], **split(df.r, df.SPY, df, i))
            if i % 20 == 0:
                ctl.append(row)
            if gain.iloc[i] >= GAIN and i >= nxt:
                f = df.r.iloc[i + 1:i + H + 1]
                eps.append({**row, "earn_share": f[f.index.isin(react)].sum() / f.sum(),
                            "top3_share": f.nlargest(3).sum() / f.sum(), "n_earn": f.index.isin(react).sum()})
                nxt = i + H
    ep, ct = pd.DataFrame(eps), pd.DataFrame(ctl)
    (OUT / "mega_news").mkdir(parents=True, exist_ok=True)
    _dst = OUT / "mega_news" / "drivers_30.csv"
    _tmp = str(_dst) + ".tmp"
    ep.to_csv(_tmp, index=False)
    os.replace(_tmp, _dst)
    print(f"{len(ep)} episodes of +30% in 60 sessions ({ep.ticker.nunique()} tickers), 2020 out; control {len(ct)} windows")
    parts = ["total", "market", "sector", "own"]
    sh = ep[parts[1:]].div(ep.total, axis=0)
    print("\nlog-return split, mean (median share of the total)")
    for p in parts:
        print(f"  {p:7} episodes {ep[p].mean():+.1%} ({sh[p].median() if p != 'total' else 1:.0%})   any window {ct[p].mean():+.1%}")
    print(f"\nSPY over the episode: mean {np.expm1(ep.spy).mean():+.1%}, median {np.expm1(ep.spy).median():+.1%};"
          f" SPY >= +10%: {(np.expm1(ep.spy) >= .1).mean():.0%} of episodes; market part >= half the gain: {(sh.market >= .5).mean():.0%}")
    print(f"own part >= half the gain: {(sh.own >= .5).mean():.0%}; sector part >= half: {(sh.sector >= .5).mean():.0%}")
    print(f"earnings day inside: {(ep.n_earn > 0).mean():.0%}; share of the gain on earnings days: mean {ep.earn_share.mean():.0%},"
          f" median {ep.earn_share.median():.0%}; on the 3 best days: median {ep.top3_share.median():.0%}")
    print("\nepisodes by year (share of ticker-windows that made +30%)")
    ep["year"], ct["year"] = ep.date.dt.year, ct.date.dt.year
    print(pd.DataFrame({"episodes": ep.groupby("year").size(), "SPY mean": np.expm1(ep.groupby("year").spy.mean()),
                        "own mean": ep.groupby("year").own.mean()}).to_string(float_format=lambda v: f"{v:+.1%}"))
    print("\nby sector ETF (episodes, mean own / sector / market)")
    print(ep.groupby("etf")[["market", "sector", "own"]].agg(["size", "mean"]).iloc[:, [0, 1, 3, 5]]
          .to_string(float_format=lambda v: f"{v:+.1%}"))
    print("\nmost episodes:", ep.ticker.value_counts().head(12).to_dict())
    return ep


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", type=int, default=2017)
    main(ap.parse_args().start)
