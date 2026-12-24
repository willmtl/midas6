"""Six bond trading ideas on ETF total returns (cached daily bars + dividends; no fetch).

1 fallen angels (ANGL vs HYG), 2 NAV discount (blocked, see reports/hyg_nav_discount.md), 3 credit lead
(refuted before, see reports/hyg_credit_putspread.md), 4 month-end extension on corporate bond ETFs,
5 rate trend on TLT, 6 credit carry (HYG over IEF) with a trend filter. IS before 2020, OOS 2020+.
Run: deck-stack exec backend -- python -m engine.experiments.bond_ideas
"""
import numpy as np
import pandas as pd
from pathlib import Path

C = Path(__file__).resolve().parents[1] / ".cache"
SPLIT = "2020-01-01"


def _latest(pattern):
    fs = sorted(C.glob(pattern))
    return fs and max(fs, key=lambda f: (-int(f.stem.split("_")[1][:4]), f.stem.split("_")[-1]))


def tr(tk):
    """Daily total return: raw close plus cash dividend on its ex-date."""
    b = pd.read_parquet(_latest(f"bars/{tk}_*.parquet"))
    b = b[~b.index.duplicated()].sort_index()
    px = b["adj_close"]  # split-adjusted; dividends are scaled by the same factor below
    f = b["adj_close"] / b["close"]
    d = pd.read_parquet(_latest(f"dividends/{tk}_*.parquet"))
    d = d.drop_duplicates("ex_dividend_date").assign(ex=lambda x: pd.to_datetime(x["ex_dividend_date"]))
    div = d.groupby("ex")["cash_amount"].sum().reindex(px.index).fillna(0) * f
    return ((px + div) / px.shift() - 1).dropna()


def stats(r, ppy=252):
    r = r.dropna()
    if len(r) < 20:
        return "n/a"
    eq = (1 + r).cumprod()
    cagr = eq.iloc[-1] ** (ppy / len(r)) - 1
    sh = r.mean() / r.std() * np.sqrt(ppy)
    dd = (eq / eq.cummax() - 1).min()
    return f"CAGR {cagr:+.1%} Sharpe {sh:.2f} DD {dd:.1%}"


def halves(r, ppy=252):
    return f"IS {stats(r[:SPLIT], ppy)} | OOS {stats(r[SPLIT:], ppy)}"


def tails(r, label):
    """Mean with and without the best 5% of periods, so one burst can't carry the verdict."""
    r = r.dropna()
    cut = r.quantile(.95)
    print(f"  {label}: n {len(r)} mean {r.mean():+.3%} median {r.median():+.3%} "
          f"mean w/o top 5% {r[r < cut].mean():+.3%} p5 {r.quantile(.05):+.3%} min {r.min():+.3%}")


def monthly(r):
    return (1 + r).resample("ME").prod() - 1


def main():
    R = {tk: tr(tk) for tk in ["ANGL", "HYG", "JNK", "LQD", "VCIT", "AGG", "TLT", "IEF", "SHY", "BIL", "SPY"]}
    for tk, r in R.items():
        print(f"{tk:5s} {r.index[0]:%Y-%m-%d} {halves(r)}")

    print("\n== 1 Fallen angels: ANGL vs HYG (common span)")
    a, h = R["ANGL"].align(R["HYG"], join="inner")
    beta = np.cov(a, h)[0, 1] / h.var()
    print(f"  beta ANGL on HYG {beta:.2f}")
    print("  ANGL", halves(a))
    print("  HYG ", halves(h))
    ls = a - h  # long ANGL short HYG (self-financing), and beta-hedged
    print("  ANGL-HYG", halves(ls))
    print("  ANGL-beta*HYG", halves(a - beta * h))
    m = monthly(a - h)
    tails(m[:SPLIT], "monthly ANGL-HYG IS")
    tails(m[SPLIT:], "monthly ANGL-HYG OOS")
    print("  by year:", " ".join(f"{y}:{v:+.1%}" for y, v in ((1 + (a - h)).groupby(a.index.year).prod() - 1).items()))

    print("\n== 4 Month-end extension: last 3 sessions of the month vs other days, 1bp/side")
    hedged = {"LQD-IEF": R["LQD"] - R["IEF"], "LQD-.5TLT-.5IEF": R["LQD"] - .5 * R["TLT"] - .5 * R["IEF"],
              "VCIT-IEF": R["VCIT"] - R["IEF"]}  # duration-hedged: is it credit or just the Treasury month-end?
    for tk in ["LQD", "VCIT", "AGG", "HYG", "ANGL", "TLT", "IEF", *hedged]:
        r = (hedged.get(tk) if tk in hedged else R[tk]).dropna()
        me = r.groupby(r.index.to_period("M")).cumcount(ascending=False) < 3
        for nm, part in (("IS", r[:SPLIT]), ("OOS", r[SPLIT:])):
            w = me.reindex(part.index)
            on, off = part[w], part[~w]
            t = (on.mean() - off.mean()) / np.sqrt(on.var() / len(on) + off.var() / len(off))
            trade = monthly(part[w]).sub(2e-4)  # one 3-day hold per month, 1bp each side
            print(f"  {tk:5s} {nm}: ME {on.mean():+.3%}/d other {off.mean():+.3%}/d t {t:+.2f} | per trade "
                  f"mean {trade.mean():+.3%} median {trade.median():+.3%} win {(trade > 0).mean():.0%} n {len(trade)}")
        tr_all = monthly(r[me]).sub(2e-4)
        tails(tr_all, f"{tk} month-end trade all")
        yr = tr_all.groupby(tr_all.index.year).sum()
        print(f"    years positive {(yr > 0).sum()}/{len(yr)}:", " ".join(f"{y}:{v:+.2%}" for y, v in yr.items()))

    print("\n== 5 Rate trend: hold TLT when its 12m (or 6m) total return > BIL's, else BIL; signal at month close")
    t, b = R["TLT"].align(R["BIL"], join="left")
    b = b.fillna(R["SHY"].reindex(t.index)).fillna(0)  # BIL starts 2007: SHY before
    mt, mb = monthly(t), monthly(b)
    for look in (3, 6, 12):
        sig = ((1 + mt).rolling(look).apply(np.prod) > (1 + mb).rolling(look).apply(np.prod)).shift()
        strat = np.where(sig == 1, mt, mb)
        strat = pd.Series(strat, mt.index)[look:] - sig.diff().abs()[look:].fillna(0) * 2e-4
        print(f"  {look}m: {halves(strat, 12)} | in TLT {sig[look:].mean():.0%}")
        tails(strat - mb[look:], f"{look}m excess over T-bills by month")
    print(f"  TLT buy&hold: {halves(mt, 12)}")

    print("\n== 6 Credit carry: HYG minus IEF (duration-matched-ish), raw and with HYG > 200d MA filter")
    h, i = R["HYG"].align(R["IEF"], join="inner")
    c = h - i
    print("  carry", halves(c))
    tails(monthly(c)[:SPLIT], "monthly carry IS")
    tails(monthly(c)[SPLIT:], "monthly carry OOS")
    eq = (1 + h).cumprod()
    on = (eq > eq.rolling(200).mean()).shift().fillna(False)
    filt = h.where(on, i) - on.astype(int).diff().abs().fillna(0) * 2e-4
    print("  HYG buy&hold    ", halves(h))
    print("  HYG else IEF 200d", halves(filt), f"| in HYG {on.mean():.0%}")
    print("  IEF buy&hold    ", halves(i))
    print("  60/40 SPY/IEF ref", halves(.6 * R["SPY"].reindex(i.index) + .4 * i))
    print("  corr monthly carry vs SPY:", round(monthly(c).corr(monthly(R["SPY"].reindex(c.index))), 2))


if __name__ == "__main__":
    main()
