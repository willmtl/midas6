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
                maxdd=(eq / eq.cummax() - 1).min() * 100,
                upcap=ret[up].mean() / s[up].mean() * 100, dncap=ret[dn].mean() / s[dn].mean() * 100)


def main():
    # all daily-candle tickers minus sector/benchmark ETFs (Fundamental table is empty in this DB)
    from core.models import Candle, Sector
    etfs = set(Sector.objects.values_list("etf", flat=True)) | {"QQQ"}
    tks = set(Candle.objects.filter(interval="1d").values_list("ticker", flat=True).distinct()) - etfs | {"SPY"}
    print(f"universe {len(tks)} tickers; loading candles ...", flush=True)
    big = pd.DataFrame.from_records(list(Candle.objects.filter(ticker__in=list(tks), interval="1d")
                                         .values_list("ticker", "date", "close", "volume")),
                                    columns=["tk", "date", "c", "v"])
    big["date"] = pd.to_datetime(big["date"])
    close = big.pivot_table(index="date", columns="tk", values="c", aggfunc="last")
    vol = big.pivot_table(index="date", columns="tk", values="v", aggfunc="last")
    spy = close.pop("SPY"); vol.pop("SPY")
    idx = spy.dropna().index
    close = close.reindex(idx); close = close.loc[:, close.notna().sum() > WIN]
    dvol = (close * vol.reindex(idx)[close.columns]).rolling(63, min_periods=40).median()
    rets = close.pct_change(fill_method=None)
    last = close.apply(pd.Series.last_valid_index)
    close_ff = close.ffill()                          # delisted: hold last close
    spy = spy.reindex(idx); m = spy.pct_change().to_numpy()
    me = spy.groupby(idx.to_period("M")).tail(1).index
    me = me[(me >= START) & (np.searchsorted(idx, me) >= WIN)]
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
            rows.append(pd.DataFrame(dict(date=d, tk=close.columns[cols], bu=bu, bd=bd, asym=bu - bd, beta=b, fwd=fwd)))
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
    t["fwd"] = t.groupby("date").fwd.transform(lambda x: x.clip(x.quantile(.01), x.quantile(.99)))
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


if __name__ == "__main__":
    main()
