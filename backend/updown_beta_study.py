"""
Up/down beta study: can we hold stocks that rise with SPY but don't fall with it?

At every month-end, for each stock (price >= $5, 63d median dollar volume >= $5M, 252 clean daily returns):
  b_up = beta vs SPY on SPY-up days of the trailing 252d, b_dn = same on SPY-down days, asym = b_up - b_dn.
Tests:
  1. persistence: cross-sectional Spearman of trailing asym / b_dn vs the NEXT 252d realized value.
  2. trading: equal-weight quintiles on asym (and on b_dn, and plain beta for reference), monthly rebalance,
     next-month returns; CAGR / Sharpe / max DD and realized up/down capture vs SPY.
Delisted names keep their last close (no survivorship drop).

Run:  docker compose exec -T backend python -u updown_beta_study.py
"""
import django, os
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings"); django.setup()
import numpy as np, pandas as pd

WIN = 252
MIN_PRICE, MIN_DVOL = 5.0, 5e6
START = os.environ.get("START", "2005-01-01")


def betas(r, m):
    """Column-wise (b_up, b_dn, beta) of returns r (T x N) on market m (T,), no NaNs in r."""
    out = []
    for mask in (m > 0, m < 0, np.ones_like(m, bool)):
        x, y = m[mask], r[mask]
        xc = x - x.mean()
        out.append(xc @ (y - y.mean(0)) / (xc @ xc))
    return out


def stats(ret, spy):
    ret = ret.dropna()
    s = spy.reindex(ret.index)
    eq = (1 + ret).cumprod()
    yrs = len(ret) / 12
    up, dn = s > 0, s < 0
    return dict(cagr=(eq.iloc[-1] ** (1 / yrs) - 1) * 100, sharpe=ret.mean() / ret.std() * 12 ** 0.5,
                maxdd=(eq / eq.cummax().clip(lower=1) - 1).min() * 100,
                upcap=ret[up].mean() / s[up].mean() * 100, dncap=ret[dn].mean() / s[dn].mean() * 100)


def main():
    # all daily-candle tickers minus sector/benchmark ETFs (Fundamental table is empty in this DB)
    from core.models import Candle, Sector
    etfs = set(Sector.objects.values_list("etf", flat=True)) | {"QQQ"}
    tks = set(Candle.objects.filter(interval="1d").values_list("ticker", flat=True).distinct()) - etfs | {"SPY"}
    print(f"universe {len(tks)} tickers; loading candles ...", flush=True)
    big = pd.DataFrame.from_records(list(Candle.objects.filter(ticker__in=list(tks), interval="1d")
                                         .values_list("ticker", "date", "high", "low", "close", "volume")),
                                    columns=["tk", "date", "h", "l", "c", "v"])
    big["date"] = pd.to_datetime(big["date"])
    close = big.pivot_table(index="date", columns="tk", values="c", aggfunc="last")
    vol = big.pivot_table(index="date", columns="tk", values="v", aggfunc="last")
    hi = big.pivot_table(index="date", columns="tk", values="h", aggfunc="last")
    lo = big.pivot_table(index="date", columns="tk", values="l", aggfunc="last")
    spy = close.pop("SPY"); vol.pop("SPY")
    idx = spy.dropna().index
    close = close.reindex(idx); close = close.loc[:, close.notna().sum() > WIN]
    dvol = (close * vol.reindex(idx)[close.columns]).rolling(63, min_periods=40).median()
    rets = close.pct_change(fill_method=None)
    # A/D line 63-session change, scaled by 63 sessions of average volume (-1..1): volume-confirmed accumulation
    h, l, v = hi.reindex(idx)[close.columns], lo.reindex(idx)[close.columns], vol.reindex(idx)[close.columns]
    clv = (((close - l) - (h - close)) / (h - l)).where(h > l, 0.0)
    ad = (clv * v).fillna(0).cumsum()
    adchg = (ad - ad.shift(63)) / v.rolling(63, min_periods=40).mean() / 63
    last = close.apply(pd.Series.last_valid_index)
    close_ff = close.ffill()                          # delisted: hold last close
    spy = spy.reindex(idx); m = spy.pct_change().to_numpy()
    me = spy.groupby(idx.to_period("M")).tail(1).index
    me = me[(me >= START) & (np.searchsorted(idx, me) >= WIN)]
    if idx[-1] < idx[-1] + pd.offsets.BMonthEnd(0):     # data ends mid-month: the last "month-end" is a partial month
        me = me[:-1]
    print(f"{close.shape[1]} names with history; {len(me)} month-ends {me[0].date()}..{me[-1].date()}", flush=True)

    R = rets.to_numpy()
    rows, persist = [], []
    for k, d in enumerate(me):
        i = idx.get_loc(d)
        win = R[i - WIN + 1:i + 1]
        ok = (~np.isnan(win).any(0)) & (np.nan_to_num(np.abs(win)).max(0) < 0.5) & (close.iloc[i].to_numpy() >= MIN_PRICE) & (dvol.iloc[i].to_numpy() >= MIN_DVOL)
        if ok.sum() < 100:
            continue
        cols = np.flatnonzero(ok)
        bu, bd, b = betas(win[:, cols], m[i - WIN + 1:i + 1])
        nxt = me[k + 1] if k + 1 < len(me) else None
        if nxt is not None:
            fwd = (close_ff.loc[nxt].to_numpy()[cols] / close.iloc[i].to_numpy()[cols]) - 1
            # names already delisted before d never pass ok; names that die next month keep last close
            bu63, bd63, _ = betas(win[-63:, cols], m[i - 62:i + 1])
            ex = {}
            for hm in (3, 6, 12):     # excess vs SPY over hm months (NaN past the data end)
                if k + hm < len(me):
                    e = me[k + hm]
                    ex[f"x{hm}"] = close_ff.loc[e].to_numpy()[cols] / close.iloc[i].to_numpy()[cols] - spy[e] / spy[d]
                else:
                    ex[f"x{hm}"] = np.nan
            rows.append(pd.DataFrame(dict(date=d, tk=close.columns[cols], bu=bu, bd=bd, asym=bu - bd, beta=b, fwd=fwd,
                                          asym63=bu63 - bd63, ad=adchg.iloc[i].to_numpy()[cols], **ex)))
        j = i + WIN
        if j < len(idx):
            fw = R[i + 1:j + 1, cols]
            ok2 = ~np.isnan(fw).any(0)
            if ok2.sum() >= 100:
                fu, fd, fb = betas(fw[:, ok2], m[i + 1:j + 1])
                sp = lambda a, c: pd.Series(a[ok2]).rank().corr(pd.Series(c).rank())
                persist.append(dict(date=d, asym=sp(bu - bd, fu - fd), bd=sp(bd, fd), bu=sp(bu, fu), beta=sp(b, fb)))
    t = pd.concat(rows, ignore_index=True)
    # shortcut: clip per-date 1/99 pct instead of repairing unadjusted splits in the forward month
    for c in ("fwd", "x3", "x6", "x12"):
        t[c] = t.groupby("date")[c].transform(lambda x: x.clip(x.quantile(.01), x.quantile(.99)))
    print(f"stock-months {len(t)}, names {t.tk.nunique()}, avg names/month {t.groupby('date').size().mean():.0f}\n")

    p = pd.DataFrame(persist)
    print("1. persistence: Spearman trailing 252d vs next 252d (mean over month-ends, % months > 0)")
    for c in ("beta", "bu", "bd", "asym"):
        print(f"   {c:<5} {p[c].mean():+.3f}  ({(p[c] > 0).mean()*100:.0f}% > 0)")

    spy_m = spy.reindex(me).pct_change().shift(-1).dropna()
    spy_m.index = me[:len(spy_m)]
    print(f"\n2. quintile portfolios, equal weight, monthly, {t.date.min().date()}..{t.date.max().date()}")
    print(f"   {'sort':<6}{'Q':<4}{'CAGR':>7}{'Sharpe':>8}{'maxDD':>8}{'upcap':>8}{'dncap':>8}{'avg b_up':>9}{'avg b_dn':>9}")
    s0 = stats(spy_m, spy_m)
    print(f"   {'SPY':<10}{s0['cagr']:7.1f}{s0['sharpe']:8.2f}{s0['maxdd']:8.1f}{100:8.0f}{100:8.0f}")
    ew = t.groupby("date").fwd.mean(); s = stats(ew, spy_m)
    print(f"   {'EW all':<10}{s['cagr']:7.1f}{s['sharpe']:8.2f}{s['maxdd']:8.1f}{s['upcap']:8.0f}{s['dncap']:8.0f}")
    for col in ("beta", "bd", "asym"):
        q = t.groupby("date")[col].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False))
        for k in range(5):
            g = t[q == k]
            s = stats(g.groupby("date").fwd.mean(), spy_m)
            print(f"   {col:<6}{'Q'+str(k+1):<4}{s['cagr']:7.1f}{s['sharpe']:8.2f}{s['maxdd']:8.1f}"
                  f"{s['upcap']:8.0f}{s['dncap']:8.0f}{g.bu.mean():9.2f}{g.bd.mean():9.2f}")
    # the literal ask: high b_up AND low b_dn (top 40% b_up, bottom 40% b_dn)
    hu = t.groupby("date").bu.rank(pct=True) >= 0.6
    ld = t.groupby("date").bd.rank(pct=True) <= 0.4
    g = t[hu & ld]; s = stats(g.groupby("date").fwd.mean(), spy_m)
    print(f"   {'hiUp+loDn':<10}{s['cagr']:7.1f}{s['sharpe']:8.2f}{s['maxdd']:8.1f}{s['upcap']:8.0f}{s['dncap']:8.0f}"
          f"{g.bu.mean():9.2f}{g.bd.mean():9.2f}  ({g.groupby('date').size().mean():.0f} names/mo)")
    t.attrs["spy_m"] = spy_m
    accumulation(t)


def accumulation(t):
    """Is a high up/down gap accumulation? Then it should pay over 3-12 months, more so with A/D volume support."""
    print("\n3. forward excess vs SPY, mean of per-date means % (overlapping windows; t = mean / se of dates)")
    q5 = lambda col: t.groupby("date")[col].transform(lambda x: pd.qcut(x.rank(method="first"), 5, labels=False))
    def line(label, g):
        cells = []
        for c in ("x3", "x6", "x12"):
            pd_ = g.groupby("date")[c].mean().dropna() * 100
            cells.append(f"{c:>4} {pd_.mean():+6.2f} (t {pd_.mean() / pd_.std() * len(pd_) ** .5:+5.1f})")
        print(f"   {label:<26} n/mo {len(g) / g.date.nunique():5.0f}  " + "  ".join(cells))
    allx = t.copy()
    for c in ("x3", "x6", "x12"):          # demean per date so cells read as vs the universe, not vs SPY
        allx[c] = t[c] - t.groupby("date")[c].transform("mean")
    print("   (demeaned per date: vs the equal-weight universe)")
    for col in ("asym", "asym63"):
        q = q5(col)
        for k in (0, 4):
            line(f"{col} Q{k + 1}", allx[q == k])
    qa, qd = q5("asym"), q5("ad")
    line("ad Q5 (accumulating)", allx[qd == 4])
    line("ad Q1 (distributing)", allx[qd == 0])
    line("asym Q5 & ad Q5", allx[(qa == 4) & (qd == 4)])
    line("asym Q5 & ad Q1", allx[(qa == 4) & (qd == 0)])
    q63 = q5("asym63")
    line("asym63 Q5 & ad Q5", allx[(q63 == 4) & (qd == 4)])
    line("asym63 Q5 & beta >= 1", allx[(q63 == 4) & (t.beta >= 1)])
    print("\n   monthly-held portfolios (1m fwd, equal weight): cagr / sharpe / maxdd / upcap / dncap; "
          "3m t on non-overlapping quarters")
    spy_m = t.attrs["spy_m"]
    for label, g in [("EW all", t), ("ad Q5", t[qd == 4]), ("asym63 Q5", t[q63 == 4]),
                     ("asym63 Q5 & ad Q5", t[(q63 == 4) & (qd == 4)]), ("asym Q5 & ad Q5", t[(qa == 4) & (qd == 4)])]:
        st = stats(g.groupby("date").fwd.mean(), spy_m)
        g3 = allx.loc[g.index].groupby("date").x3.mean().dropna().iloc[::3] * 100
        print(f"   {label:<20}{st['cagr']:7.1f}{st['sharpe']:7.2f}{st['maxdd']:8.1f}{st['upcap']:6.0f}{st['dncap']:6.0f}"
              f"   3m vs EW {g3.mean():+5.2f} (t {g3.mean() / g3.std() * len(g3) ** .5:+4.1f}, n {len(g3)})")
    # robustness of the best cell (picked after looking): halves, and monthly turnover
    g = t[(q63 == 4) & (qd == 4)]
    pm, em = g.groupby("date").fwd.mean(), t.groupby("date").fwd.mean()
    for lo_, hi_ in (("2016", "2021-06"), ("2021-07", "2026")):
        a1, b1 = stats(pm[lo_:hi_], spy_m), stats(em[lo_:hi_], spy_m)
        sp1 = stats(spy_m[lo_:hi_], spy_m)
        print(f"   {lo_}..{hi_}: combo {a1['cagr']:5.1f} / {a1['sharpe']:.2f} / {a1['maxdd']:.1f}  EW {b1['cagr']:5.1f} / "
              f"{b1['sharpe']:.2f}  SPY {sp1['cagr']:5.1f} / {sp1['sharpe']:.2f}")
    names = g.groupby("date").tk.apply(set)
    to = [1 - len(names.iloc[k] & names.iloc[k - 1]) / len(names.iloc[k]) for k in range(1, len(names))]
    print(f"   combo names replaced per month: {np.mean(to) * 100:.0f}%")


if __name__ == "__main__":
    main()
