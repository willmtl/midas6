"""Shared library for the SEC-fundamentals ideas (engine/reports/new_ideas_2026-12-25.md 55-98, new_ideas_2026-12-26.md 53-68
and 23), 2026-12-26.

Data: engine/.cache/sec_xbrl/frames/{tag}.parquet (XBRL frames 2009-2026, latest filed value per period, NOT point-in-time:
restatement bias), company_tickers.parquet (current list only: survivorship bias, delisted names missing, and an old price
history under a reused ticker can belong to another issuer). Prices: engine/.cache/bars (px() file choice of ideas100/h.py),
adj_close for returns, unadjusted close for market cap.

Availability (no filed date in frames): quarter-end values (10-Q) usable 45 days after the period end, fiscal-year-end values
(10-K) 90 days after; a signal is formed at the month-end on or after that date and traded at that close (next-month return).

  qser(tags)        quarterly long table (cik, q, val, avail) for flows (3-month value; Q4 = FY - Q1..Q3 when only FY filed)
  ttm(tags)         trailing-4-quarter sum (or the FY value at a fiscal year end), same layout
  inst(tags)        balance-sheet instants (cik, q, val, avail)
  snap(df, col)     month x cik matrix of the latest available value (stale after 7 months -> NaN)
  P                 month-end panel: adj (adj close), cl (unadjusted close), mcap, dv (60d median $ volume), r1 (next-month
                    return, daily returns clipped to [-90%, +300%] against bad split prints), univ(n) top-n by dollar volume.
  xs(...)           cross-sectional test: long-only top-quantile vs equal-weight universe, IS / OOS / ex-top-10-months, plus
                    the long-only portfolio's CAGR / Sharpe / DD (monthly, 10 bp per side on turnover)."""
import glob, os, re, json
import numpy as np, pandas as pd

C = 'engine/.cache/'
X = C + 'sec_xbrl/'
D = X + 'derived/'
os.makedirs(D, exist_ok=True)
OUT = []


def say(*a):
    s = ' '.join(str(x) for x in a); OUT.append(s); print(s, flush=True)


# ---------------------------------------------------------------- prices
def _bars_index():
    best = {}
    for f in glob.glob(f'{C}bars/*.parquet'):
        m = re.search(r'/([^/]+)_(\d{4}-\d\d-\d\d)_(\d{4}-\d\d-\d\d)\.parquet$', f)
        if not m:
            continue
        tk, s, e = m.groups()
        k = (e[:7], -pd.Timestamp(s).value)
        if tk not in best or k > best[tk][0]:
            best[tk] = (k, f)
    return {t: v[1] for t, v in best.items()}


def tickers():
    t = pd.read_parquet(X + 'company_tickers.parquet')
    return t.drop_duplicates('cik')            # first listed ticker per CIK (SEC orders by size)


def build_daily():
    """daily wide panels (columns = cik) of adj_close, close, $ volume from 2009; cached in sec_xbrl/derived."""
    fs = [D + f'daily_{k}.parquet' for k in ('adj', 'cl', 'dv')]
    if all(os.path.exists(f) for f in fs):
        return [pd.read_parquet(f) for f in fs]
    idx = _bars_index(); t = tickers()
    A, Cl, V = {}, {}, {}
    for cik, tk in zip(t.cik, t.ticker):
        f = idx.get(tk)
        if f is None:
            continue
        try:
            d = pd.read_parquet(f, columns=['close', 'adj_close', 'volume'])
        except Exception:
            continue
        d = d[d.index >= '2009-01-01']
        if len(d) < 60:
            continue
        d = d[~d.index.duplicated()]
        A[cik], Cl[cik], V[cik] = d.adj_close.astype('float32'), d.close.astype('float32'), (d.close * d.volume).astype('float32')
    out = [pd.DataFrame(x).sort_index() for x in (A, Cl, V)]
    for o, f in zip(out, fs):
        o.columns = o.columns.astype(str); o.to_parquet(f)
    return [pd.read_parquet(f) for f in fs]


class Panel:
    pass


def panel():
    adj, cl, dv = build_daily()
    for x in (adj, cl, dv):
        x.columns = x.columns.astype('int64'); x.index = pd.to_datetime(x.index)
    adj = adj[adj.index <= '2026-12-24']
    cl, dv = cl.reindex(adj.index), dv.reindex(adj.index)
    r = adj.pct_change(fill_method=None)
    r = r.where(r.isna() | ((r > -0.9) & (r < 3.0)), 0.0)        # bad split prints / ticker splices
    P = Panel()
    P.rd = r.astype('float32')
    me = adj.index.to_series().groupby(adj.index.to_period('M')).max()
    me = me[me.index < pd.Period('2026-12', 'M')]    # last full month = Nov 2026 (formation), Dec partial dropped below
    P.me = me
    mon = adj.index.to_period('M')
    gross = (1 + r.fillna(0)).groupby(mon).prod()
    alive = r.notna().groupby(mon).sum() > 0
    mr = (gross - 1).where(alive).clip(upper=3.0)          # > +300% in a month in a liquid name = splice artifact
    P.r1 = mr.shift(-1).reindex(me.index)              # next-month return (Dec 2026 partial excluded)
    P.r1.iloc[-1] = np.nan
    P.adj = adj.reindex(me.values); P.adj.index = me.index
    P.cl = cl.ffill(limit=5).reindex(me.values); P.cl.index = me.index
    P.dv = dv.rolling(60, min_periods=40).median().reindex(me.values); P.dv.index = me.index
    P.months = me.index
    # market cap: cover-page shares x unadjusted close at the cover date, carried by total return to later months
    sh = pd.read_parquet(X + 'frames/EntityCommonStockSharesOutstanding.parquet')
    sh = sh[sh.cik.isin(adj.columns)]
    sh = sh.sort_values('end').drop_duplicates(['cik', 'end'], keep='last')
    days = adj.index
    pos = days.searchsorted(sh.end.values, side='right') - 1
    ok = pos >= 0
    sh = sh[ok]; pos = pos[ok]
    ci = adj.columns.get_indexer(sh.cik)
    c0 = cl.to_numpy()[pos, ci]; a0 = adj.to_numpy()[pos, ci]
    sh = sh.assign(u=sh.val.values * c0 / a0, avail=days[pos] + pd.Timedelta(days=3))
    sh = sh[np.isfinite(sh.u) & (sh.u > 0)]
    U = snap(sh.assign(q=sh.end.dt.to_period('M')), 'u', P.months, stale=8)
    P.mcap = (U * P.adj).astype('float64')
    P.mcap = P.mcap.where(P.mcap > 0)
    # ADRs / multi-class filers can report ordinary or total shares: an implausible market cap / 60-day median $ volume
    # (> 3000 days of turnover) is dropped (e.g. BNTX 18T, XTIA 27T, VOD, BeiGene in the raw build)
    P.mcap = P.mcap.where(P.mcap / P.dv < 3000)
    return P


def univ(P, n=1000, minpx=5.0, mincap=None):
    ok = P.cl.ge(minpx) & P.mcap.notna() & P.dv.notna()
    if mincap:
        ok &= P.mcap.ge(mincap)
    rk = P.dv.where(ok).rank(axis=1, ascending=False)
    return rk.le(n).fillna(False).astype(bool)


# ---------------------------------------------------------------- fundamentals
def _qm(end):
    return (pd.to_datetime(end) + pd.Timedelta(days=15)).dt.to_period('M') - 1


_FY = None


def fy_months():
    """set of fiscal-year-end months (1..12) per cik, from annual NetIncomeLoss / Revenues frames."""
    global _FY
    if _FY is None:
        parts = []
        for t in ('NetIncomeLoss', 'Revenues', 'Assets'):
            if t == 'Assets':
                continue
            d = pd.read_parquet(X + f'frames/{t}.parquet', columns=['cik', 'end', 'period'])
            d = d[d.period.str.len() == 6]
            parts.append(pd.DataFrame({'cik': d.cik, 'm': _qm(d.end).dt.month}))
        d = pd.concat(parts)
        _FY = d.groupby('cik').m.agg(lambda s: s.mode().iloc[0]).to_dict()
    return _FY


def _read(tags):
    parts = []
    for i, t in enumerate(tags if isinstance(tags, (list, tuple)) else [tags]):
        f = X + f'frames/{t}.parquet'
        if not os.path.exists(f):
            continue
        d = pd.read_parquet(f)
        d['pri'] = i
        parts.append(d)
    return pd.concat(parts, ignore_index=True)


def inst(tags, how='first'):
    """balance-sheet instants. Several tags: first available in list order (how='first') or max."""
    d = _read(tags)
    d = d[d.period.str.endswith('I')]
    d['q'] = _qm(d.end)
    d = d.sort_values(['cik', 'q', 'pri'] if how == 'first' else ['cik', 'q', 'val'], ascending=[True, True, how == 'first'])
    d = d.drop_duplicates(['cik', 'q'])
    fy = fy_months()
    isfy = d.q.dt.month.values == d.cik.map(fy).fillna(12).values
    d['avail'] = d.end + pd.to_timedelta(np.where(isfy, 90, 45), 'D')
    return d[['cik', 'q', 'val', 'avail']].reset_index(drop=True)


def qser(tags, how='first'):
    """quarterly 3-month flows; Q4 derived as FY - (Q1+Q2+Q3) when the quarter frame is missing."""
    d = _read(tags)
    d['q'] = _qm(d.end)
    d['ann'] = d.period.str.len() == 6
    key = ['cik', 'q', 'ann']
    d = d.sort_values(key + (['pri'] if how == 'first' else ['val']), ascending=[True, True, True, how == 'first'])
    d = d.drop_duplicates(key)
    Q = d[~d.ann][['cik', 'q', 'val', 'end']].copy()
    Q['avail'] = Q.end + pd.Timedelta(days=45)
    A = d[d.ann][['cik', 'q', 'val', 'end']].copy()
    # derive missing fiscal Q4
    qi = Q.set_index(['cik', 'q']).val
    rows = []
    have = set(zip(Q.cik, Q.q))
    for cik, q, v, e in zip(A.cik, A.q, A.val, A.end):
        if (cik, q) in have:
            continue
        p = [(cik, q - k) for k in (3, 6, 9)]
        if all(x in have for x in p):
            rows.append((cik, q, v - sum(qi[x] for x in p), e))
    if rows:
        q4 = pd.DataFrame(rows, columns=['cik', 'q', 'val', 'end'])
        q4['avail'] = q4.end + pd.Timedelta(days=90)
        Q = pd.concat([Q, q4], ignore_index=True)
    # fiscal Q4 frames reported in the 10-K are known only 90 days out
    fy = fy_months()
    isfy = Q.q.dt.month.values == Q.cik.map(fy).fillna(12).values
    Q['avail'] = Q.end + pd.to_timedelta(np.where(isfy, 90, 45), 'D')
    return Q.sort_values(['cik', 'q'])[['cik', 'q', 'val', 'avail']].reset_index(drop=True)


def annual(tags, how='first'):
    d = _read(tags)
    d = d[d.period.str.len() == 6]
    d['q'] = _qm(d.end)
    d = d.sort_values(['cik', 'q'] + (['pri'] if how == 'first' else ['val']), ascending=[True, True, how == 'first'])
    d = d.drop_duplicates(['cik', 'q'])
    d['avail'] = d.end + pd.Timedelta(days=90)
    return d[['cik', 'q', 'val', 'avail']].reset_index(drop=True)


def ttm(tags, how='first'):
    """trailing 4 quarters (all 4 present and consecutive), else the FY value at a fiscal year end."""
    Q = qser(tags, how)
    w = Q.pivot(index='q', columns='cik', values='val')
    w = w.reindex(pd.period_range(w.index.min(), w.index.max(), freq='M'))
    s = w + w.shift(3) + w.shift(6) + w.shift(9)
    s = s.stack().dropna().rename('val').reset_index().rename(columns={'level_0': 'q'})
    s = s.merge(Q[['cik', 'q', 'avail']], on=['cik', 'q'])
    A = annual(tags, how)
    s = pd.concat([s, A[~A.set_index(['cik', 'q']).index.isin(s.set_index(['cik', 'q']).index)]], ignore_index=True)
    return s.sort_values(['cik', 'q']).reset_index(drop=True)


def lagq(df, k=4):
    """value k quarters earlier (same cik), aligned on q."""
    o = df[['cik', 'q', 'val']].copy(); o['q'] = o.q + 3 * k
    return df.merge(o.rename(columns={'val': 'prev'}), on=['cik', 'q'], how='left')


def combine(*dfs, names=None, opt=()):
    """merge several (cik, q, val, avail) tables on (cik, q): columns = names, avail = latest of the parts.
    names listed in opt are left-joined (may be NaN); the others are required."""
    out = None
    for d, nm in zip(dfs, names):
        x = d[["cik", "q", "val", "avail"]].rename(columns={"val": nm, "avail": "av_" + nm})
        out = x if out is None else out.merge(x, on=["cik", "q"], how="left" if nm in opt else "inner")
    av = [c for c in out.columns if c.startswith('av_')]
    out['avail'] = out[av].max(axis=1)
    return out.drop(columns=av)


def snap(df, col, months, stale=7):
    """month (period) x cik: latest value with avail <= month-end (by fiscal period q), NaN once older than `stale` months."""
    d = df[['cik', 'q', col, 'avail']].dropna()
    d = d[np.isfinite(d[col])]
    d = d.assign(am=pd.to_datetime(d.avail).dt.to_period('M'))
    # a value available mid-month is used from that month-end on
    d = d.sort_values(['cik', 'am', 'q']).drop_duplicates(['cik', 'am'], keep='last')
    w = d.pivot(index='am', columns='cik', values=col)
    d = d.assign(qo=pd.PeriodIndex(d.q).asi8)
    qq = d.pivot(index="am", columns="cik", values="qo")
    allm = pd.period_range(min(w.index.min(), months.min()), max(w.index.max(), months.max()), freq='M')
    w = w.reindex(allm)
    # keep the latest fiscal period: an older q made available later (e.g. a derived Q4 at +90 after the next 10-Q) is dropped
    qo = qq.reindex(allm).astype(float)
    qmax = qo.ffill().cummax()
    w = w.where(qo.isna() | (qo >= qmax))
    w = w.ffill(limit=stale)
    return w.reindex(months)


# ---------------------------------------------------------------- evaluation
def st(r, ppy=12):
    r = r.dropna()
    if len(r) < 6 or r.std() == 0:
        return (np.nan, np.nan, np.nan)
    e = (1 + r).cumprod()
    return ((e.iloc[-1] ** (ppy / len(r)) - 1) * 100, r.mean() / r.std() * ppy ** .5, (e / e.cummax() - 1).min() * 100)


def ports(P, sig, U, q=0.2, top=True, minn=10):
    """equal-weight long-only portfolio of the top (or bottom) quantile of sig within universe U at each month-end;
    returns (port next-month return net of 10 bp/side turnover, EW universe return, n names)."""
    s = sig.where(U)
    rk = s.rank(axis=1, pct=True, ascending=not top)
    n = s.notna().sum(1)
    sel = rk.le(q) & n.ge(minn / q).values[:, None]
    r1 = P.r1
    pr = r1.where(sel).mean(1)
    uw = r1.where(U & sig.notna()).mean(1)
    w = sel.astype(float).div(sel.sum(1).replace(0, np.nan), axis=0).fillna(0)
    to = w.diff().abs().sum(1) / 2
    pr = pr - to * 0.001 * 2
    pr[sel.sum(1) == 0] = np.nan
    return pr, uw, sel.sum(1)


def xs(lbl, P, sig, U, q=0.2, top=True, start='2010-06', bench=None):
    """report: long-only quantile portfolio vs EW universe (same names with a signal)."""
    pr, uw, n = ports(P, sig, U, q, top)
    m = pr.index >= pd.Period(start, 'M')
    pr, uw, n = pr[m], uw[m], n[m]
    ok = pr.notna() & uw.notna()
    pr, uw, n = pr[ok], uw[ok], n[ok]
    ex = pr - uw
    if len(ex) < 12:
        say(f'{lbl}: too few months ({len(ex)})'); return None
    IS = ex.index < pd.Period('2024-01', 'M')
    def tt(x):
        return f"{x.mean()*100:+.2f}%/mo med {x.median()*100:+.2f} t {x.mean()/x.std()*len(x)**.5:+.1f} hit {(x>0).mean():.0%}" if len(x) > 2 else 'n/a'
    dt = ex.drop(ex.nlargest(10).index)
    a, i, o = st(pr), st(pr[IS]), st(pr[~IS])
    ua, ui, uo = st(uw), st(uw[IS]), st(uw[~IS])
    say(f"{lbl}  [{ex.index[0]}..{ex.index[-1]}, {n.mean():.0f} names, {'top' if top else 'bottom'} {q:.0%}]")
    say(f"   excess vs EW universe: all {tt(ex)} | IS<2024 {tt(ex[IS])} | OOS 2024+ {tt(ex[~IS])} | ex best 10 months {dt.mean()*100:+.2f}%/mo")
    say(f"   long-only CAGR/Sharpe/DD: all {a[0]:6.1f} {a[1]:5.2f} {a[2]:6.1f} | IS {i[0]:6.1f} {i[1]:5.2f} {i[2]:6.1f} | OOS {o[0]:6.1f} {o[1]:5.2f} {o[2]:6.1f}"
        f"   (EW universe: all {ua[0]:6.1f} {ua[1]:5.2f} | IS {ui[0]:6.1f} {ui[1]:5.2f} | OOS {uo[0]:6.1f} {uo[1]:5.2f})")
    return dict(ex=ex, pr=pr, uw=uw, IS=(ex[IS].mean(), ex[IS].mean() / ex[IS].std() * IS.sum() ** .5),
                OOS=(ex[~IS].mean(), ex[~IS].mean() / ex[~IS].std() * (~IS).sum() ** .5 if (~IS).sum() > 2 else np.nan), drop10=dt.mean())


def avoid(lbl, P, flag, U, start='2010-06'):
    """avoid filter: flagged names' next-month excess vs EW universe, and the gain from dropping them from the universe."""
    U = U.fillna(False).astype(bool)
    fl = (flag.reindex_like(U).fillna(False).astype(bool) & U).astype(bool)
    r1 = P.r1
    uw = r1.where(U).mean(1)
    fr = r1.where(fl).mean(1)
    kept = r1.where(U & ~fl).mean(1)
    m = (uw.index >= pd.Period(start, 'M')) & uw.notna()
    uw, fr, kept, nf = uw[m], fr[m], kept[m], fl.sum(1)[m]
    ex, gain = (fr - uw).dropna(), (kept - uw)
    IS = lambda s: s[s.index < pd.Period('2024-01', 'M')]
    OS = lambda s: s[s.index >= pd.Period('2024-01', 'M')]
    tt = lambda x: f"{x.mean()*100:+.2f}%/mo med {x.median()*100:+.2f} t {x.mean()/x.std()*len(x)**.5:+.1f}" if len(x) > 2 else 'n/a'
    say(f"{lbl}  [avoid filter; {nf.mean():.0f} of {U[m.values if hasattr(m,'values') else m].sum(1).mean():.0f} names flagged on average]")
    say(f"   flagged names vs EW universe: all {tt(ex)} | IS {tt(IS(ex))} | OOS {tt(OS(ex))} | ex worst 10 months {ex.drop(ex.nsmallest(10).index).mean()*100:+.2f}%/mo")
    say(f"   universe minus flagged vs universe: all {tt(gain)} | IS {tt(IS(gain))} | OOS {tt(OS(gain))} | ex best 10 months {gain.drop(gain.nlargest(10).index).mean()*100:+.3f}%/mo")
    fa, fi, fo = st(fr.dropna()), st(IS(fr).dropna()), st(OS(fr).dropna())
    say(f"   flagged-names EW portfolio CAGR/Sharpe/DD all {fa[0]:.1f} {fa[1]:.2f} {fa[2]:.1f} | IS {fi[0]:.1f} {fi[1]:.2f} | OOS {fo[0]:.1f} {fo[1]:.2f}")
    a, i, o = st(kept.dropna()), st(IS(kept).dropna()), st(OS(kept).dropna())
    b, bi, bo = st(uw), st(IS(uw)), st(OS(uw))
    say(f"   EW ex-flagged CAGR/Sharpe/DD all {a[0]:.1f} {a[1]:.2f} {a[2]:.1f} | IS {i[0]:.1f} {i[1]:.2f} | OOS {o[0]:.1f} {o[1]:.2f}   "
        f"vs EW universe all {b[0]:.1f} {b[1]:.2f} {b[2]:.1f} | IS {bi[0]:.1f} {bi[1]:.2f} | OOS {bo[0]:.1f} {bo[1]:.2f}")
    return ex, gain


def save(name, title, verdict):
    open(f'engine/reports/{name}.md', 'w').write(f"# {title}\n\n{verdict}\n\n```\n" + '\n'.join(OUT) + "\n```\n")


def selq(P, sig, U, q=0.2, top=True, minn=10):
    """boolean month x cik selection of the top (bottom) quantile within U."""
    s = sig.where(U)
    rk = s.rank(axis=1, pct=True, ascending=not top)
    return rk.le(q) & s.notna().sum(1).ge(minn / q).values[:, None]


def daily_port(P, sel):
    """daily EW return of the names selected at each month-end, held over the next month (daily rebalanced EW)."""
    r = P.rd
    pm = r.index.to_period('M') - 1
    S = sel.reindex(columns=r.columns).fillna(False).astype(bool).reindex(pm).fillna(False).to_numpy()
    R = r.to_numpy()
    m = S & np.isfinite(R)
    n = m.sum(1)
    out = np.where(n > 0, np.where(m, R, 0).sum(1) / np.maximum(n, 1), np.nan)
    return pd.Series(out, r.index)
