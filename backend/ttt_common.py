"""Shared helpers for the things_to_try (ttt_*) studies. Point-in-time universe = swing_scanner.pit_top(n): each year the top n
US names by the PRIOR year's average dollar volume with $5B+ revenue available that year (DB candles, delisted names kept).
Signals are known at the close of day d; entry is the close of d+1 (one session later, no same-close fill); exit at the close
h sessions after entry. Excess = stock minus the equal-weight live universe over the same window. A delisted name is held at
its last close (cash) after its series ends. IS = 2020-2023, OOS = 2024+ (no partial last month: events need a full window).
Tests: clustered by calendar month (each month's mean event excess = one observation), t from monthly means; group
comparisons use the monthly paired difference. Pass = same sign and |t| > 2 in both halves and BH q < 0.10 across the item."""
import os, numpy as np, pandas as pd
from statistics import NormalDist

IS, OOS = ("2020-01-01", "2023-12-31"), ("2024-01-01", "2026-12-31")
REP = "/app/engine/reports"


def panel(n=500, start="2016-01-01", fields=("open", "high", "low", "close", "volume")):
    """dict field -> DataFrame (date x ticker), plus 'live' membership mask and 'ew' daily equal-weight live return."""
    import pickle
    fn = f"/app/engine/.cache/ttt_panel_{n}_{start}.pkl"
    if os.path.exists(fn):
        return pickle.load(open(fn, "rb"))
    P = _panel(n, start, fields)
    _tmp = str(fn) + ".tmp"
    pickle.dump(P, open(_tmp, "wb"))
    os.replace(_tmp, fn)
    return P


def _panel(n, start, fields):
    from swing_scanner import pit_top
    top = pit_top(n)
    from core.models import Candle
    names = sorted({t for s in top.values() for t in s} | {"SPY"})
    rows = list(Candle.objects.filter(ticker__in=names, interval="1d", date__gte=start).values_list("ticker", "date", *fields))
    df = pd.DataFrame(rows, columns=["t", "d", *fields])
    df["d"] = pd.to_datetime(df.d)
    P = {f: df.pivot(index="d", columns="t", values=f).astype(float).sort_index() for f in fields}
    cnt = P["close"].notna().sum(1)                       # drop exchange holidays carrying a handful of stray bars
    keep = cnt >= .5 * cnt.median()
    P = {f: x[keep] for f, x in P.items()}
    idx = P["close"].index
    live = pd.DataFrame(False, idx, P["close"].columns)
    for y, s in top.items():
        if y <= idx[-1].year:
            live.loc[str(y), [t for t in s if t in live.columns and t != "SPY"]] = True
    live &= P["close"].notna()
    P["live"] = live
    c = P["close"]
    last = c.apply(lambda s: s.last_valid_index())
    cf = c.ffill()
    for t in cf.columns:                                  # no ffill BEFORE the first bar; after the last bar = cash at last close
        fv = c[t].first_valid_index()
        if fv is not None:
            cf.loc[:fv - pd.Timedelta(days=1), t] = np.nan
    P["cf"] = cf
    r = cf.pct_change(fill_method=None)
    P["ret"] = r
    P["ew"] = r.where(live.shift(1, fill_value=False)).mean(1).fillna(0)
    P["ewi"] = (1 + P["ew"]).cumprod()
    P["spy"] = c["SPY"] if "SPY" in c else None
    return P


def forward(P, ev, horizons=(5, 21, 63)):
    """ev: DataFrame with columns t (ticker), d (signal date, Timestamp), plus anything else. Adds r{h} (raw %) and x{h}
    (excess vs EW %) for entry at the close of the session after d. Drops events without a full window."""
    cf, ewi = P["cf"], P["ewi"]
    idx = cf.index
    pos = idx.searchsorted(ev.d.values)                    # index of d (d must be a session; else next session)
    ev = ev.assign(i=pos)
    col = {t: k for k, t in enumerate(cf.columns)}
    A, E = cf.values, ewi.values
    ev = ev[ev.t.isin(col)].copy()
    ci = ev.t.map(col).values
    for h in horizons:
        e0, e1 = ev.i.values + 1, ev.i.values + 1 + h
        ok = e1 < len(idx)
        r = np.full(len(ev), np.nan); x = np.full(len(ev), np.nan)
        r[ok] = A[e1[ok], ci[ok]] / A[e0[ok], ci[ok]] - 1
        x[ok] = r[ok] - (E[e1[ok]] / E[e0[ok]] - 1)
        ev[f"r{h}"], ev[f"x{h}"] = 100 * r, 100 * x
    return ev


def tstat(s):
    s = pd.Series(s).dropna()
    return (s.mean() / s.std(ddof=1) * len(s) ** .5) if len(s) > 2 and s.std(ddof=1) > 0 else np.nan


def halves(ev, col, by="d"):
    """monthly-clustered mean and t in IS, OOS, all."""
    out = {}
    for k, (a, b) in {"is": IS, "oos": OOS, "all": (IS[0], OOS[1])}.items():
        e = ev[(ev[by] >= a) & (ev[by] <= b)]
        m = e.groupby(e[by].dt.to_period("M"))[col].mean()
        out[k] = (m.mean(), tstat(m), len(e))
    return out


def paired(evA, evB, col):
    """monthly mean(A) - mean(B) over months where both exist; IS/OOS/all (mean, t, nA, nB)."""
    out = {}
    for k, (a, b) in {"is": IS, "oos": OOS, "all": (IS[0], OOS[1])}.items():
        A = evA[(evA.d >= a) & (evA.d <= b)]; B = evB[(evB.d >= a) & (evB.d <= b)]
        ma = A.groupby(A.d.dt.to_period("M"))[col].mean(); mb = B.groupby(B.d.dt.to_period("M"))[col].mean()
        dd = (ma - mb).dropna()
        out[k] = (dd.mean(), tstat(dd), len(A), len(B))
    return out


def bh(p):
    p = np.asarray(p, float); n = len(p); o = np.argsort(p)
    q = np.empty(n); q[o] = np.minimum.accumulate((p[o] * n / np.arange(1, n + 1))[::-1])[::-1]
    return np.clip(q, 0, 1)


def pval(t):
    return 2 * (1 - NormalDist().cdf(abs(t))) if np.isfinite(t) else 1.0


def judge(rows):
    """rows: list of dicts with t_is, t_oos, t_all -> adds p, q, pass."""
    R = pd.DataFrame(rows)
    R["p"] = [pval(t) for t in R.t_all]
    R["q"] = bh(R.p.values)
    R["pass"] = (R.t_is.abs() > 2) & (R.t_oos.abs() > 2) & (np.sign(R.t_is) == np.sign(R.t_oos)) & (R.q < .10)
    return R


def tails(x):
    """distribution of event excess returns: quantiles, win rate, top-5% share of the total, mean without the top 1%."""
    x = pd.Series(x).dropna().sort_values()
    if len(x) < 5:
        return dict(n=len(x))
    tot = x.sum(); k5 = max(1, int(len(x) * .05)); k1 = max(1, int(len(x) * .01))
    return dict(n=len(x), mean=x.mean(), med=x.median(), p5=x.quantile(.05), p25=x.quantile(.25), p75=x.quantile(.75),
                p95=x.quantile(.95), win=(x > 0).mean() * 100, top5_share=(x.iloc[-k5:].sum() / tot * 100) if tot else np.nan,
                mean_ex_top1=x.iloc[:-k1].mean())


def metrics(r, rf=0.0):
    """daily return series -> CAGR, vol, Sharpe, Sortino, Omega(0), MaxDD, Calmar, worst day, worst month, CVaR5 (daily)."""
    r = pd.Series(r).dropna()
    if len(r) < 20:
        return {}
    eq = (1 + r).cumprod(); yrs = len(r) / 252
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    ex = r - rf / 252
    sh = ex.mean() / ex.std() * 252 ** .5 if ex.std() > 0 else np.nan
    dn = ex[ex < 0]
    so = ex.mean() / ((dn ** 2).sum() / len(ex)) ** .5 * 252 ** .5 if len(dn) else np.nan
    om = r[r > 0].sum() / -r[r < 0].sum() if (r < 0).any() else np.nan
    dd = (eq / eq.cummax().clip(lower=1) - 1).min()          # base 1 = the prior close (a first-day loss is a drawdown)
    mon = (1 + r).groupby(r.index.to_period("M")).prod() - 1
    cv = r[r <= r.quantile(.05)].mean()
    return dict(CAGR=100 * cagr, vol=100 * r.std() * 252 ** .5, Sharpe=sh, Sortino=so, Omega=om, MaxDD=100 * dd,
                Calmar=(cagr / -dd) if dd < 0 else np.nan, worst_day=100 * r.min(), worst_month=100 * mon.min(), CVaR5d=100 * cv)


def book(P, ev, h, start=IS[0]):
    """event book: each event holds equal weight from the close after d for h sessions; uninvested = cash 0. Returns daily
    return series (raw) and the same minus EW on invested days (excess)."""
    ret = P["ret"].fillna(0).values
    T, N = ret.shape
    col = {t: k for k, t in enumerate(P["cf"].columns)}
    W = np.zeros((T + 1, N))
    for i, t in zip(ev.i.values, ev.t.values):
        a, b = i + 2, min(i + 2 + h, T)
        if a < T:
            W[a, col[t]] += 1; W[b, col[t]] -= 1
    W = np.cumsum(W, 0)[:T]
    n = W.sum(1)
    pr = np.where(n > 0, (W * ret).sum(1) / np.where(n > 0, n, 1), 0.0)
    s = pd.Series(pr, P["cf"].index)
    xs = pd.Series(np.where(n > 0, pr - P["ew"].values, 0.0), P["cf"].index)
    return s[start:], xs[start:], pd.Series(n, P["cf"].index)[start:]


def fmt_metrics(name, r):
    m = metrics(r)
    if not m:
        return f"| {name} | n/a |"
    return (f"| {name} | {m['CAGR']:.1f} | {m['vol']:.1f} | {m['Sharpe']:.2f} | {m['Sortino']:.2f} | {m['Omega']:.2f} | {m['MaxDD']:.1f} | "
            f"{m['Calmar']:.2f} | {m['worst_day']:.1f} | {m['worst_month']:.1f} | {m['CVaR5d']:.2f} |")


MHEAD = "| book | CAGR % | vol % | Sharpe | Sortino | Omega | MaxDD % | Calmar | worst day % | worst month % | CVaR5 day % |\n|---" + "|---" * 10 + "|"


def book_table(P, groups, h):
    """groups: {name: ev}. Metrics for each event book in IS, OOS and all, raw and excess-vs-EW."""
    lines = [MHEAD]
    for name, ev in groups.items():
        r, x, n = book(P, ev, h)
        for lab, (a, b) in {"IS": IS, "OOS": OOS, "all": (IS[0], OOS[1])}.items():
            lines.append(fmt_metrics(f"{name} raw {lab}", r[a:b]))
            lines.append(fmt_metrics(f"{name} excess {lab}", x[a:b]))
        lines.append(f"| {name}: invested days {100 * (n > 0).mean():.0f}%, mean positions {n[n > 0].mean():.1f} |")
    ew = P["ew"]
    for lab, (a, b) in {"IS": IS, "OOS": OOS, "all": (IS[0], OOS[1])}.items():
        lines.append(fmt_metrics(f"EW universe {lab}", ew[a:b]))
    return "\n".join(lines)


def tails_table(groups, col):
    rows = []
    for name, ev in groups.items():
        for lab, (a, b) in {"IS": IS, "OOS": OOS}.items():
            e = ev[(ev.d >= a) & (ev.d <= b)]
            t = tails(e[col]); t["group"] = f"{name} {lab}"; rows.append(t)
    return pd.DataFrame(rows).set_index("group").round(2).to_string()


def comp_rows(item, label, evA, evB, cols):
    rows = []
    for c in cols:
        p = paired(evA, evB, c)
        rows.append(dict(item=item, test=f"{label} {c}", d_is=p["is"][0], t_is=p["is"][1], d_oos=p["oos"][0], t_oos=p["oos"][1],
                         d_all=p["all"][0], t_all=p["all"][1], nA=p["all"][2], nB=p["all"][3]))
    return rows


def level_rows(item, label, ev, cols):
    rows = []
    for c in cols:
        p = halves(ev, c)
        rows.append(dict(item=item, test=f"{label} {c}", d_is=p["is"][0], t_is=p["is"][1], d_oos=p["oos"][0], t_oos=p["oos"][1],
                         d_all=p["all"][0], t_all=p["all"][1], nA=p["all"][2], nB=np.nan))
    return rows


def first_per(ev, gap=21):
    """one event per ticker per `gap` sessions (the first)."""
    ev = ev.sort_values(["t", "i" if "i" in ev else "d"])
    keep, last = [], {}
    for k, (t, i) in enumerate(zip(ev.t.values, ev.i.values)):
        if t not in last or i - last[t] >= gap:
            keep.append(k); last[t] = i
    return ev.iloc[keep]


def write(name, doc, body):
    _aw_dst = f"{REP}/{name}.md"
    _aw_tmp = str(_aw_dst) + ".tmp"
    open(_aw_tmp, "w").write(f"# {name}\n\n{doc.strip()}\n\n{body}\n")
    os.replace(_aw_tmp, _aw_dst)
    print(body)


def month_ends(P, start=IS[0]):
    idx = P["close"].index
    me = idx.to_series().groupby(idx.to_period("M")).max()
    return me[me >= start].values


def fundamentals():
    """FinancialReport rows (quarterly) with avail_date (period_end + 45 days, the PIT key). TTM sums and YoY values."""
    import django; os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings"); django.setup()
    from core.models import FinancialReport
    cols = ["ticker", "period_end", "avail_date", "revenue", "net_income", "operating_cash_flow", "total_assets", "inventory",
            "shares_outstanding"]
    F = pd.DataFrame(list(FinancialReport.objects.filter(period_end__gte="2014-01-01").values_list(*cols)), columns=cols)
    F["period_end"] = pd.to_datetime(F.period_end); F["avail_date"] = pd.to_datetime(F.avail_date)
    F = F.sort_values(["ticker", "period_end"]).reset_index(drop=True)
    from pit_fundamentals import repaired_avail_dates   # raw DB avail_date can be <= period_end (look-ahead)
    F["avail_date"] = pd.concat([repaired_avail_dates(x.period_end, x.avail_date) for _, x in F.groupby("ticker")]) if len(F) else F.avail_date
    for c in cols[3:]:
        F[c] = F[c].astype(float)
    g = F.groupby("ticker")
    gap4 = (F.period_end - g.period_end.shift(4)).dt.days
    ok4 = gap4.between(330, 400)
    gap1 = (F.period_end - g.period_end.shift(1)).dt.days
    consec = g.period_end.transform(lambda s: s.diff().dt.days.between(75, 105).astype(float).rolling(3).sum()) == 3   # 4 reports = 3 quarterly gaps
    F["rev_yoy"] = (F.revenue / g.revenue.shift(4) - 1).where(ok4 & (g.revenue.shift(4) > 0))
    F["rev_acc"] = F.rev_yoy - F.groupby("ticker").rev_yoy.shift(1).where(gap1.between(75, 105))
    for c in ["net_income", "operating_cash_flow"]:
        F[c + "_ttm"] = g[c].transform(lambda s: s.rolling(4).sum()).where(consec)
        F[c + "_ttm_yoy"] = F[c + "_ttm"] - F.groupby("ticker")[c + "_ttm"].shift(4).where(ok4)
    return F


def asof(F, P, cols, dates):
    """for each date in dates, the latest report per ticker with avail_date <= date -> long frame (t, d, cols)."""
    out = []
    F = F.sort_values("avail_date")
    for d in dates:
        x = F[F.avail_date <= d].groupby("ticker").tail(1)
        x = x[x.avail_date > pd.Timestamp(d) - pd.Timedelta(days=200)]          # stale reports dropped
        out.append(x[["ticker", "avail_date", *cols]].assign(d=pd.Timestamp(d)))
    L = pd.concat(out).rename(columns={"ticker": "t"})
    live = P["live"]
    pos = live.index.get_indexer(L.d)
    cc = live.columns.get_indexer(L.t)
    ok = cc >= 0
    L = L[ok]; L["live"] = live.values[pos[ok], cc[ok]]
    return L[L.live]


def qspread(ev, key, col, q=5):
    """monthly cross-sectional quintiles of key; Q5 - Q1 of col per month -> (frame of monthly quintile means)."""
    e = ev.dropna(subset=[key, col]).copy()
    e["q"] = e.groupby("d")[key].transform(lambda s: pd.qcut(s.rank(method="first"), q, labels=False) + 1 if len(s) >= 5 * q else np.nan)
    m = e.groupby(["d", "q"])[col].mean().unstack()
    return m


def spread_row(item, label, m, hi=5, lo=1):
    s = (m[hi] - m[lo]).dropna()
    s.index = pd.to_datetime(s.index)
    i, o = s[IS[0]:IS[1]], s[OOS[0]:]
    return dict(item=item, test=label, d_is=i.mean(), t_is=tstat(i), d_oos=o.mean(), t_oos=tstat(o), d_all=s.mean(), t_all=tstat(s),
                nA=len(s), nB=np.nan)


def closes(tickers, start="2016-01-01"):
    """DB daily closes (split-adjusted, price only) for tickers outside the PIT panel, e.g. ETFs."""
    import django; os.environ.setdefault("DJANGO_SETTINGS_MODULE", "rotation.settings"); django.setup()
    from core.models import Candle
    rows = list(Candle.objects.filter(ticker__in=list(tickers), interval="1d", date__gte=start).values_list("ticker", "date", "close"))
    df = pd.DataFrame(rows, columns=["t", "d", "c"]); df["d"] = pd.to_datetime(df.d)
    return df.pivot(index="d", columns="t", values="c").astype(float).sort_index()[list(tickers)]
