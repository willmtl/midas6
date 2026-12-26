"""Idea 22 (engine/reports/new_ideas_2026-12-26b.md, master #247), 2026-12-26: IBIT weekly 0.20-delta covered call sold at 09:45
after an overnight BTC jump (> 3% since the prior 16:00) instead of 15:50. Kill: credit gain < 1% of premium.
Parent: covered-call lead (idea 47, ccbook in bh.py; n_ibit.py 60.9 / 2.68 vs baseline 60.3 / 2.66).

Data: engine/.cache/chain5m/IBIT/<sale day>_<expiration>.parquet (5-minute whole-chain NBBO, 2024-11-19..2026-12-22).
No IBIT intraday bars on disk, so spot at each mark = put-call parity (median over the 3 strikes where |call mid - put mid| is
smallest). Calls: Black-Scholes IV from the 5m mid (bisection), delta, pick nearest 0.20 in the lead's expiration (Friday, the
5-9 DTE expiry nearest 7 days). Credit at the bid; sensitivity at the 0.68 fill = mid - 0.68 (mid - bid). Cycle P&L per share =
credit - intrinsic at the expiration close, in bp of the sale-day IBIT close (same denominator for every time, so the stock leg
cancels). BTC overnight move = BTC hourly (crypto1h, bar open = price at the bar start) at the latest hour start <= sale mark vs
16:00 of the prior IBIT session. All OOS (IBIT options start 2024-11)."""
exec(open('engine/experiments/ideas100c/bh.py').read())
import pathlib
base_rows()

C5 = pathlib.Path('engine/.cache/chain5m/IBIT')
NY = 'America/New_York'
_b = pd.read_parquet(sorted(pathlib.Path('engine/.cache/crypto1h').glob('BTC-USD.CC_*.parquet'))[-1])
BO = pd.Series(_b.open.values, pd.to_datetime(_b.dt, utc=True).dt.tz_convert(NY)).sort_index()
BO = BO[~BO.index.duplicated()]
TIMES = ['09:35', '09:45', '10:00', '10:30', '12:00', '15:50']
_cache = {}


def load5(d0, ex):
    k = (d0, ex)
    if k not in _cache:
        f = C5 / f"{d0:%Y%m%d}_{ex:%Y%m%d}.parquet"
        _cache[k] = pd.read_parquet(f) if f.exists() else None
    return _cache[k]


def pick(d0, ex, hhmm, delta=.20):
    q = load5(d0, ex)
    if q is None:
        return None
    ts = pd.Timestamp(f"{d0:%Y-%m-%d} {hhmm}", tz=NY)
    g = q[q.timestamp == ts]
    g = g[(g.bid > 0) & (g.ask >= g.bid)]
    c, p = g[g.right.str.upper().str[0] == 'C'], g[g.right.str.upper().str[0] == 'P']
    if len(c) < 3 or len(p) < 3:
        return None
    T = ((ex + pd.Timedelta(hours=16)).tz_localize(NY) - ts).total_seconds() / 86400 / 365
    r = float(P.TB.asof(d0.tz_localize(None)) if hasattr(P.TB, 'asof') else 0) * 252
    r = 0. if not np.isfinite(r) else r
    m = c.merge(p, on='strike', suffixes=('c', 'p'))
    m['mc'], m['mp'] = (m.bidc + m.askc) / 2, (m.bidp + m.askp) / 2
    if len(m) < 3:
        return None
    m = m.loc[(m.mc - m.mp).abs().nsmallest(3).index]
    S = float(np.median(m.mc - m.mp + m.strike * np.exp(-r * T)))
    c = c.assign(mid=(c.bid + c.ask) / 2)
    c = c[(c.strike > S) & (c.strike < 1.4 * S) & (c.mid > .02)]
    if not len(c):
        return None
    Sv, Kv, mv = np.full(len(c), S), c.strike.values, c.mid.values
    lo, hi = np.full(len(c), 1e-3), np.full(len(c), 4.)
    for _ in range(40):
        mid_ = (lo + hi) / 2; fz = _bsc(Sv, Kv, T, mid_, r) - mv
        hi = np.where(fz > 0, mid_, hi); lo = np.where(fz > 0, lo, mid_)
    c = c.assign(iv=(lo + hi) / 2)
    c['delta'] = P.bsp(Sv, Kv, T, c.iv.values, r)[1] + 1
    c = c[(c.iv > .05) & (c.iv < 3.9)]
    if not len(c):
        return None
    x = c.loc[(c.delta - delta).abs().idxmin()]
    return dict(S=S, K=x.strike, bid=x.bid, ask=x.ask, mid=x.mid, iv=x.iv, delta=x.delta)


# ---- every Friday with a lead expiry (5-9 DTE nearest 7), every time mark
icl_days = ICL.dropna().index
rows = []; nfri = 0
for d0, g in ICALLS.groupby('date'):
    g = g[(g.dte >= 5) & (g.dte <= 9)]
    if not len(g):
        continue
    ex = g.expiration.iloc[(g.dte - 7).abs().argmin()]
    if ex > ICL.index.max():
        continue
    prev = icl_days[icl_days < d0]
    if not len(prev) or d0 not in ICL.index:
        continue
    prev = prev[-1]; S0 = ICL[d0]; st = ICL.asof(ex); nfri += 1
    b16 = BO.asof(pd.Timestamp(f"{prev:%Y-%m-%d} 16:00", tz=NY))
    for t in TIMES:
        z = pick(d0, ex, t)
        if z is None:
            continue
        bt = BO.asof(pd.Timestamp(f"{d0:%Y-%m-%d} {t}", tz=NY))
        f68 = z['mid'] - .68 * (z['mid'] - z['bid'])
        pay = max(st - z['K'], 0)
        rows.append(dict(d0=d0, ex=ex, t=t, S=z['S'], K=z['K'], iv=z['iv'], delta=z['delta'], spr=(z['ask'] - z['bid']) / z['mid'],
                         cr=z['bid'] / S0, cr68=f68 / S0, pnl=(z['bid'] - pay) / S0, pnl68=(f68 - pay) / S0, bid=z['bid'], f68=f68,
                         btc=bt / b16 - 1, ibit_gap=z['S'] / ICL[prev] - 1, exp_move=st / z['S'] - 1))
X = pd.DataFrame(rows)
print(f"\n{X.d0.nunique()} of {nfri} settled Fridays with a 5m chain ({X.d0.min():%Y-%m-%d}..{X.d0.max():%Y-%m-%d}); marks per time: "
      + ", ".join(f"{t} {(X.t == t).sum()}" for t in TIMES))
c15 = X[X.t == '15:50'].set_index('d0')
_chk = ICALLS[ICALLS.date.isin(c15.index)]
print(f"  parity spot at 15:50 vs IBIT 16:00 close: median |diff| {((c15.S / ICL.reindex(c15.index)) - 1).abs().median():.3%}; "
      f"5m 15:50 pick median delta {c15.delta.median():.3f}, IV {c15.iv.median():.0%}, bid-ask/mid {c15.spr.median():.1%}")
W = X.pivot_table(index='d0', columns='t', values=['cr', 'cr68', 'pnl', 'pnl68', 'iv', 'btc', 'spr', 'K', 'S', 'bid', 'f68', 'delta', 'ibit_gap'])
W = W.dropna(subset=[('pnl', '15:50')])

LEAD = set()
CC = {k: ccbook(B['pos ' + k]) for k in SLV}
for k in SLV: LEAD |= set(CC[k][1].d0)


def pct(s):
    q = s.quantile([.1, .25, .5, .75, .9]) * 1e4
    return f"p10 {q[.1]:+.0f} p25 {q[.25]:+.0f} med {q[.5]:+.0f} p75 {q[.75]:+.0f} p90 {q[.9]:+.0f}"


def compare(lbl, m, t, fill=''):
    """alt time t vs 15:50 on Fridays mask m. bp of the sale-day close."""
    a, b = W[('pnl' + fill, t)][m], W[('pnl' + fill, '15:50')][m]
    ok = a.notna() & b.notna(); a, b = a[ok], b[ok]
    if not len(a):
        print(f"  {lbl:34s} n 0"); return None
    d = a - b
    ca, cb = W[('cr' + fill, t)][m][ok], W[('cr' + fill, '15:50')][m][ok]
    cg = (ca / cb - 1)
    dv = (W[('iv', t)][m][ok] - W[('iv', '15:50')][m][ok]) * 100
    d10 = d.drop(d.nlargest(min(10, len(d) - 1)).index) if len(d) > 1 else d
    print(f"  {lbl:34s} n {len(d):3d} | credit {t} vs 15:50 median {ca.median() * 1e4:4.0f} vs {cb.median() * 1e4:4.0f} bp, gain/premium med "
          f"{cg.median():+.1%} (p25 {cg.quantile(.25):+.0%} p75 {cg.quantile(.75):+.0%}), IV {dv.median():+.1f} pts | cycle P&L med "
          f"{a.median() * 1e4:+.0f} vs {b.median() * 1e4:+.0f} bp | diff {pct(d)}, hit {(d > 0).mean():.0%}, sum {d.sum() * 100:+.2f}%, "
          f"ex best 10 sum {d10.sum() * 100:+.2f}% med {d10.median() * 1e4:+.0f}")
    return d


bt = W[('btc', '09:45')]
print(f"\nBTC move 09:45 vs prior 16:00 on {bt.notna().sum()} Fridays: {pct(bt).replace('bp', '')} (x1e4); |move| > 3% on {(bt.abs() > .03).sum()} "
      f"(up {(bt > .03).sum()}, down {(bt < -.03).sum()}); corr with IBIT gap at 09:45 {bt.corr(W[('ibit_gap', '09:45')]):.2f}")
print("\n=== 09:45 vs 15:50 by BTC overnight move (all Fridays / Fridays the lead actually sold) ===")
for fill, fl in (('', 'credit at bid'), ('68', 'credit at 0.68 fill')):
    print(f" -- {fl}")
    for nm, msk in (('all', bt.notna() | True), ('BTC > +2%', bt > .02), ('BTC > +3%', bt > .03), ('BTC > +5%', bt > .05),
                    ('BTC < -2%', bt < -.02), ('BTC < -3%', bt < -.03), ('BTC < -5%', bt < -.05), ('|BTC| <= 2%', bt.abs() <= .02)):
        compare(nm, msk, '09:45', fill)
        compare(nm + ' (lead weeks)', msk & W.index.isin(LEAD), '09:45', fill)
print("\n=== timing sweep, all Fridays (credit at bid; 0.68 fill below) ===")
for fill in ('', '68'):
    for t in TIMES[:-1]:
        compare(f"{t}{' fill .68' if fill else ''}", bt.notna() | True, t, fill)
print("\n=== by year, time minus 15:50 cycle P&L (all Fridays, bid): n / median bp / sum % ===")
for t in TIMES[:-1]:
    d = (W[('pnl', t)] - W[('pnl', '15:50')]).dropna()
    print(f"  {t}: " + " | ".join(f"{y} n {len(v)} med {v.median() * 1e4:+.0f} sum {v.sum() * 100:+.2f}%"
                                  for y, v in d.groupby(d.index.year)))
print("\n=== timing sweep on BTC > +3% Fridays ===")
for t in TIMES[:-1]:
    compare(f"{t} BTC > +3%", bt > .03, t)
print("\n=== bid-ask / mid by time (median, all Fridays) === " + ", ".join(f"{t} {W[('spr', t)].median():.1%}" for t in TIMES))
J = W[bt > .03]
print("\n=== BTC > +3% Fridays, cycle detail (bp of close) ===")
for d0, r in J.iterrows():
    print(f"  {d0:%Y-%m-%d} BTC {r[('btc', '09:45')]:+.1%} IBIT gap {r[('ibit_gap', '09:45')]:+.1%} | 09:45 K {r[('K', '09:45')]:.0f} bid {r[('bid', '09:45')]:.2f} "
          f"IV {r[('iv', '09:45')]:.0%} P&L {r[('pnl', '09:45')] * 1e4:+5.0f} | 15:50 K {r[('K', '15:50')]:.0f} bid {r[('bid', '15:50')]:.2f} "
          f"IV {r[('iv', '15:50')]:.0%} P&L {r[('pnl', '15:50')] * 1e4:+5.0f} | lead week {d0 in LEAD}")


# ---- splice: on chosen Fridays sell the 5m pick at time t (same expiry) instead of the 15:50 call
def ccbook_alt(pos, alt):
    book = pd.Series(0., ix); rr = []; busy = pd.Timestamp('1900-01-01'); nalt = 0
    for d0, g in ICALLS.groupby('date'):
        if d0 not in ix or pos.get(d0, 0) <= 0 or d0 < busy:
            continue
        g = g[(g.dte >= 5) & (g.dte <= 9)]
        if not len(g):
            continue
        g = g[g.dte == g.dte.iloc[(g.dte - 7).abs().argmin()]]
        x = g.loc[(g.delta - .2).abs().idxmin()].copy()
        if d0 in alt:
            x['strike'], x['bid'] = alt[d0]; nalt += 1
        span = ix[(ix > d0) & (ix <= x.expiration)]
        flat = span[(pos.reindex(span) <= 0).to_numpy()]
        if len(flat):
            d1 = flat[0]; a = IQ.ask.get((d1, x.expiration, x.strike), np.nan)
            if not a > 0:
                a = max(ICL.asof(d1) - x.strike, 0) + .5 * x.bid
            how = 'bought back'
        else:
            d1 = span[-1] if len(span) else d0; a = max(ICL.asof(x.expiration) - x.strike, 0); how = 'expired'
        ret = (x.bid - a) / x.S; book[d1] += pos[d0] * ret; busy = d1 + pd.Timedelta(days=1) if how == 'bought back' else x.expiration
        rr.append((d0, d1, how, ret, ICL.asof(x.expiration) / x.S - 1, pos[d0], x.delta, x.dte, d0 in alt))
    return book, pd.DataFrame(rr, columns=['d0', 'd1', 'how', 'ret', 'und', 'pos', 'delta', 'dte', 'alt']), nalt


def with_cc(D):
    global O, Ov
    O = O0.copy()
    for k in D: O[k] = O0[k] + D[k][0]
    Ov = O.to_numpy(); e = pd.Series(ev(w0), ix); O = O0.copy(); Ov = O.to_numpy()
    return e


print("\n=== splice into the covered-call lead (main weights w0) ===")
e47 = with_cc(CC); row("47 lead: weekly 0.20 call at 15:50 (comparator)", e47); judge('rerun main', e47, EB)
for nm, t, msk in (('09:45 when BTC > +3%', '09:45', bt > .03), ('09:45 when BTC > +2%', '09:45', bt > .02),
                   ('09:45 when BTC > +5%', '09:45', bt > .05), ('09:45 every Friday', '09:45', bt.notna() | True),
                   ('10:00 every Friday', '10:00', bt.notna() | True), ('12:00 every Friday', '12:00', bt.notna() | True)):
    alt = {d: (W.loc[d, ('K', t)], W.loc[d, ('bid', t)]) for d in W.index[msk] if np.isfinite(W.loc[d, ('bid', t)])}
    D = {}
    for k in SLV:
        bk, R, na = ccbook_alt(B['pos ' + k], alt); D[k] = (bk, R)
        old = CC[k][1].set_index('d0').ret; new = R.set_index('d0').ret
        ch = R[R.alt].d0
        print(f"  {nm} / {k}: {na} changed calls; changed-call sum {new.reindex(ch).sum() * 100:+.2f}% vs 15:50 {old.reindex(ch).sum() * 100:+.2f}% per $1")
    e = with_cc(D); row(f"22 {nm}", e); judge('rerun main', e, EB); judge('covered-call lead (47)', e, e47)
