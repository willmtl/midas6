#!/usr/bin/env python3
"""MAGIC FORMULA (video SNKRYjuQVtw: Greenblatt, mktcap >= $500M, profitable, rank by earnings yield EBIT/EV + return
on capital, top 30, hold a year; claimed 2017-2026 ~level with the S&P 500, > 5 pts/yr over the base pool, -6.9% in
2022). PIT FinancialReport, TTM operating income (rolling 4Q, value_ttm_bakeoff helper). ROC = EBIT / (equity + debt
- cash) (no net PP&E field, so invested capital stands in for Greenblatt's NWC + net fixed assets). Financials and
utilities excluded (sector from the holdings / GIC map). Twelve overlapping monthly sleeves of 30, each held 12 months
(= yearly hold, staggered). Base pool = EW of every eligible name. Delisted names realize at their last price.
Run: deck-stack exec backend -- python -u /app/magic_formula_study.py (needs the project .data: delisted_gic.json; from a worktree
copy /app to /tmp with the .data json files, the exec user cannot write /app/.data)
"""
import os, json, warnings
warnings.filterwarnings("ignore")
import numpy as np, pandas as pd
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
import django
django.setup()

from pathlib import Path
import config, sector_holdings, price_basis
from seq_fundamental_study import load_candles, load_financial_reports
from trend_stock_studies import _pit_monthly_panel, _ret_delist, CRYPTO
from backtest_lowpb import _monthly_close, BENCH
from survivorship_smallcap_study import MAJOR_EXCH, GIC_FILE, GIC_TO_ETF, _usd_factor_matrix
from value_ttm_bakeoff import _pit_ttm_panel

OUT = Path(__file__).resolve().parent.parent / "engine" / "reports" / "magic_formula.txt"
N, HOLD, MIN_CAP = 30, 12, 5e8
SKIP = {"XLF", "XLU"}


def stats(r):
    r = pd.Series(r).dropna()
    if len(r) < 12:
        return f"n {len(r)}"
    eq = (1 + r).cumprod()
    cagr = eq.iloc[-1] ** (12 / len(r)) - 1
    k = max(1, len(r) // 20)
    cut = (1 + r.sort_values().iloc[:-k]).prod() ** (12 / len(r)) - 1
    return (f"CAGR {cagr*100:+6.1f}% maxDD {(eq / eq.cummax() - 1).min()*100:6.1f}% "
            f"CAGR w/o best 5% months {cut*100:+6.1f}% n {len(r)}")


def main():
    etfs = {n: e for n, e in config.SECTOR_ETFS.items() if e not in CRYPTO}
    sector = {}
    for n, e in etfs.items():
        for t in sector_holdings.get_holdings(n):
            if t not in (e, BENCH) and t not in CRYPTO:
                sector.setdefault(t, e)
    from core.models import FinancialReport, DelistedCompany
    have = set(FinancialReport.objects.values_list("ticker", flat=True).distinct())
    gic = json.load(open(GIC_FILE))
    exch = {d.ticker: (d.exchange or "").strip() for d in DelistedCompany.objects.filter(ticker__in=list(gic))}
    for tk, g in gic.items():
        e = GIC_TO_ETF.get((g or "").strip())
        if e and tk in have and exch.get(tk) in MAJOR_EXCH:
            sector.setdefault(tk, e)
    universe = sorted(t for t, e in sector.items() if "." not in t and e not in SKIP)   # US only, ex financials/utilities

    bench = load_candles([BENCH])[BENCH]["Close"]
    spy_m = bench.resample("ME").last()
    if pd.offsets.BMonthEnd().rollforward(bench.index.max()).normalize() > bench.index.max().normalize():
        spy_m = spy_m.iloc[:-1]                           # current month is partial
    stock_daily = load_candles(universe)
    midx = spy_m.index
    px = _monthly_close(stock_daily).reindex(midx)
    reps = load_financial_reports(universe)
    sh, eq, dtb, cash = (_pit_monthly_panel(reps, f, midx) for f in
                         ("shares_outstanding", "total_equity", "total_debt", "cash_and_equivalents"))
    ebit = _pit_ttm_panel(reps, "operating_income", midx)
    common = px.columns.intersection(sh.columns).intersection(ebit.columns)
    R = lambda p: p.reindex(index=midx, columns=common)
    px, sh, eq, dtb, cash, ebit = (R(x) for x in (px, sh, eq, dtb, cash, ebit))
    usd = _usd_factor_matrix(list(common), midx)[0]
    mcap = price_basis.as_traded_close(px) * sh * usd
    ev = mcap + (dtb.fillna(0) - cash.fillna(0)) * usd
    cap = (eq + dtb.fillna(0) - cash.fillna(0)) * usd
    ok = (mcap >= MIN_CAP) & (ebit > 0) & (ev > 0) & (cap > 0)
    ey, roc = (ebit * usd / ev).where(ok), (ebit * usd / cap).where(ok)
    score = ey.rank(axis=1, ascending=False) + roc.rank(axis=1, ascending=False)

    ret = pd.DataFrame({t: [_ret_delist(px[t], midx[i], midx[i + 1], stock_daily.get(t)["Close"] if t in stock_daily else None)
                            for i in range(len(midx) - 1)] for t in common}, index=midx[:-1])
    picks = {d: score.loc[d].dropna().nsmallest(N).index for d in midx[:-1] if ok.loc[d].sum() >= 100}
    rows = []
    for i, d in enumerate(midx[:-1]):
        sleeves = [picks[s] for s in midx[max(0, i - HOLD + 1):i + 1] if s in picks]
        if len(sleeves) < HOLD:
            continue
        sl = [ret.loc[d, list(p)].fillna(0).mean() for p in sleeves]   # a name with no price after delisting: 0
        rows.append(dict(date=midx[i + 1], magic=np.mean(sl), pool=ret.loc[d][ok.loc[d]].dropna().mean(),
                         spy=spy_m.iloc[i + 1] / spy_m.iloc[i] - 1, n_ok=int(ok.loc[d].sum())))
    df = pd.DataFrame(rows).set_index("date")
    lines = [__doc__.strip().splitlines()[0], f"months {df.index[0]:%Y-%m}..{df.index[-1]:%Y-%m}, eligible names median {df.n_ok.median():.0f}", ""]
    for era, s in [("all", df), ("2017+ (video window)", df[df.index >= "2017-01-01"]), ("2017-21", df[(df.index >= "2017-01-01") & (df.index < "2022-01-01")]),
                   ("2022+", df[df.index >= "2022-01-01"])]:
        lines.append(era)
        for c in ("magic", "pool", "spy"):
            lines.append(f"  {c:<6} {stats(s[c])}")
        x = s.magic - s.pool
        lines.append(f"  magic-pool mean {x.mean()*1200:+.1f}%/yr t {x.mean() / x.std() * np.sqrt(len(x)):+.1f}")
    yr = df.groupby(df.index.year)[["magic", "pool", "spy"]].apply(lambda g: (1 + g).prod() - 1) * 100
    lines += ["", "calendar years (%)", yr.round(1).to_string()]
    OUT.write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
