#!/usr/bin/env python3
"""Can risk-appetite signals at formation predict the flagship's next month? (best months = rebounds after a shock)
Features from daily closes (no VIX candles: SPY 21d realised vol stands in). Rank IC overall and per half, then
exposure tilts using expanding-window terciles of a signal (no look-ahead; first 24 months at 1x).
Run: deck-stack exec backend -- python -u risk_appetite_check.py"""
import os
import numpy as np, pandas as pd
from flagship_regime_check import net, comp, sh

if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings")
    import django; django.setup()
    import config
    from compute_news_effect import load_candles
    base = ["SPY", "IWM", "HYG", "IEF", "XBI", "IPO", "RSP", "SPLV", "BTC-USD"]
    etfs = sorted(set(dict(config.SECTOR_ETFS).values()))
    c = pd.DataFrame({t: x["Close"] for t, x in load_candles(base + etfs).items()}).sort_index().astype(float)
    c.index = pd.to_datetime(c.index)
    b = c[base].ffill()
    me = b.resample("ME").last()
    E = c[etfs].ffill()
    above = (E > E.rolling(200, min_periods=150).mean()).where(E.rolling(200, min_periods=150).mean().notna())
    breadth = above.mean(axis=1).resample("ME").last()
    vol = (b.SPY.pct_change().rolling(21).std() * 252 ** .5).resample("ME").last()
    r = lambda t, n: me[t].pct_change(n)
    F = pd.DataFrame({
        "spy_dd_12m": me.SPY / b.SPY.rolling(252).max().resample("ME").last() - 1,
        "iwm_dd_12m": me.IWM / b.IWM.rolling(252).max().resample("ME").last() - 1,
        "iwm_1m": r("IWM", 1), "iwm_3m": r("IWM", 3),
        "spy_vol_21d": vol, "vol_chg_1m": vol - vol.shift(1),
        "credit_1m": r("HYG", 1) - r("IEF", 1), "credit_3m": r("HYG", 3) - r("IEF", 3),
        "breadth_200d": breadth, "breadth_chg_1m": breadth - breadth.shift(1),
        "xbi_vs_spy_3m": r("XBI", 3) - r("SPY", 3), "ipo_vs_spy_3m": r("IPO", 3) - r("SPY", 3),
        "rsp_vs_spy_3m": r("RSP", 3) - r("SPY", 3), "beta_vs_lowvol_3m": r("IWM", 3) - r("SPLV", 3),
        "btc_3m": r("BTC-USD", 3),
        # rebound after a shock: down >= 10% from the 12m high but last month up
        "rebound": ((me.IWM / b.IWM.rolling(252).max().resample("ME").last() - 1 <= -0.10) & (r("IWM", 1) > 0)).astype(float),
    }).reindex(net.index)
    y = net
    h = len(y) // 2
    ic = lambda s, f: s.rank().corr(f.rank())
    print(f"{y.index[0].date()} to {y.index[-1].date()}, {len(y)} months; IC = rank corr with the flagship's next month")
    print(f"{'feature':20}{'IC':>7}{'H1':>7}{'H2':>7}   next month by tercile low / mid / high")
    for k in F:
        s = F[k].dropna(); f = y.reindex(s.index)
        if k == "rebound":
            by = f"no {f[s == 0].mean():+.1%} ({int((s == 0).sum())}) / yes {f[s == 1].mean():+.1%} ({int(s.sum())})"
        else:
            t = pd.qcut(s.rank(method="first"), 3, labels=False)
            by = " / ".join(f"{f[t == i].mean():+.1%}" for i in range(3))
        print(f"{k:20}{ic(s, f):>+7.2f}{ic(s[:h], f[:h]):>+7.2f}{ic(s[h:], f[h:]):>+7.2f}   {by}")

    # exposure tilt, no look-ahead: tercile of today's value within the signal's own history so far
    def tilt(sig, sign, lo, hi):
        s = sign * F[sig]
        pct = pd.Series([s[:i + 1].dropna().rank(pct=True).iloc[-1] if s[:i + 1].notna().sum() >= 24 and pd.notna(s.iloc[i]) else np.nan
                         for i in range(len(s))], index=s.index)
        w = np.where(pct > 2 / 3, hi, np.where(pct <= 1 / 3, lo, 1.0)); w[np.isnan(pct)] = 1.0
        return y * w, w   # shortcut: leverage cost ignored (exposure > 1 would pay margin interest)
    print(f"\nflagship 1x: total {comp(y):+.0%}  Sharpe {sh(y):.2f}  halves {comp(y[:h]):+.0%} / {comp(y[h:]):+.0%}")
    for sig in ("spy_dd_12m", "iwm_dd_12m", "credit_1m", "breadth_chg_1m", "vol_chg_1m", "beta_vs_lowvol_3m", "btc_3m"):
        sign = 1 if ic(F[sig].dropna(), y.reindex(F[sig].dropna().index)) > 0 else -1
        for lo, hi in ((0.5, 1.0), (1.0, 1.5), (0.5, 1.5)):
            x, w = tilt(sig, sign, lo, hi)
            print(f"  {sig:18}{'+' if sign > 0 else '-'} {lo:.1f}/1/{hi:.1f}x  avg exp {w.mean():.2f}  total {comp(x):+8.0%}  Sharpe {sh(x):.2f}"
                  f"  halves {comp(x[:h]):+6.0%} / {comp(x[h:]):+6.0%}")

    # rebound rule (fixed thresholds, no fitting window): exposure up when IWM is >= dd below its 12m high and last month was up
    print("\nrebound rule: IWM drawdown <= -dd and IWM 1m > 0  ->  exposure hi, else 1x")
    dd12 = (me.IWM / b.IWM.rolling(252).max().resample("ME").last() - 1).reindex(y.index)
    up1 = r("IWM", 1).reindex(y.index) > 0
    for dd in (0.05, 0.10, 0.15, 0.20):
        on = (dd12 <= -dd) & up1
        for hi in (1.5, 2.0):
            x = y * np.where(on, hi, 1.0)
            print(f"  dd {dd:.0%} x{hi}: on {int(on.sum()):3} mo (avg next {y[on].mean():+.1%} vs {y[~on].mean():+.1%})  total {comp(x):+8.0%}  Sharpe {sh(x):.2f}"
                  f"  halves {comp(x[:h]):+6.0%} / {comp(x[h:]):+6.0%}")
    on = (dd12 <= -0.10) & up1
    print("  dd 10% months:", ", ".join(f"{i.strftime('%Y-%m')} {v:+.0%}" for i, v in y[on].items()))
