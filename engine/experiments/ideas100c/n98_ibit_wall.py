"""Idea 98 (engine/reports/new_ideas_2026-12-26b.md), 2026-12-26: IBIT covered call at the open-interest wall. Same book as the covered-call
lead (idea 47: each Friday the BTC sleeve leg is held, sell the ~7-DTE IBIT call nearest 0.20 delta at the 15:50 bid), but when the prior
day's call open interest (ThetaData, engine/.cache/open_interest/IBIT) of that expiry has a wall (max OI >= K x median OI among strikes with
delta in the band) sell the wall strike instead. IBIT options from 2024-11 only: every variant changes OOS only.
  deck-stack exec backend -- timeout 3000 env PYTHONPATH=/app python -u -W ignore engine/experiments/ideas100c/n98_ibit_wall.py"""
import glob as _g, os
src = open('engine/experiments/ideas100c/n_ibit.py').read()
exec(src[:src.index('print("\\n=== comparator')])

_fs = {}
for _p in sorted(_g.glob('engine/.cache/open_interest/IBIT/*.parquet')):
    _fs[os.path.basename(_p)[:4]] = _p
_oi = pd.concat([pd.read_parquet(p) for p in _fs.values()], ignore_index=True)
_oi = _oi[_oi['right'].astype(str).str[0].str.upper() == 'C']
for _c in ('date', 'expiration'):
    _oi[_c] = pd.to_datetime(_oi[_c]).dt.normalize()
_oi = _oi.drop_duplicates(['date', 'expiration', 'strike'], keep='last')
OIC = {d: g.set_index(['expiration', 'strike'])['open_interest'] for d, g in _oi.groupby('date')}
OID = pd.DatetimeIndex(sorted(OIC))
print(f"IBIT call OI: {OID[0]:%Y-%m-%d}..{OID[-1]:%Y-%m-%d}, {len(OID)} days")


def ccwall(pos, K=2., band=(.10, .30), dte=(5, 9, 7)):
    book = pd.Series(0., ix); rows = []; busy = pd.Timestamp('1900-01-01'); st = {'calls': 0, 'wall': 0, 'nooi': 0}
    for d0, g in ICALLS.groupby('date'):
        if d0 not in ix or pos.get(d0, 0) <= 0 or d0 < busy:
            continue
        g = g[(g.dte >= dte[0]) & (g.dte <= dte[1])]
        if not len(g):
            continue
        g = g[g.dte == g.dte.iloc[(g.dte - dte[2]).abs().argmin()]]
        x = g.loc[(g.delta - .20).abs().idxmin()]; st['calls'] += 1
        k = OID.searchsorted(d0, side='left') - 1                       # prior day's OI only
        gb = g[g.delta.between(*band)]
        if k >= 0 and len(gb) >= 3:
            oi = OIC[OID[k]]
            o = pd.Series([oi.get((x.expiration, float(s)), np.nan) for s in gb.strike], gb.index).dropna()
            if len(o) >= 3:
                j = o.idxmax()
                if o[j] >= K * o.median() and gb.loc[j].strike != x.strike:
                    x = gb.loc[j]; st['wall'] += 1
            else:
                st['nooi'] += 1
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
        rows.append((d0, d1, how, ret, ICL.asof(x.expiration) / x.S - 1, pos[d0], x.delta, x.dte))
    print(f"    calls {st['calls']}, moved to the wall {st['wall']}, no OI {st['nooi']}")
    return book, pd.DataFrame(rows, columns=['d0', 'd1', 'how', 'ret', 'und', 'pos', 'delta', 'dte'])


print("\n=== comparator: covered-call lead (idea 47) ===")
CC = {k: ccbook(B['pos ' + k]) for k in SLV}
for k in SLV: ccsum(k, CC[k][1])
e47 = with_cc(CC); row("47 lead: weekly 0.20 call on both sleeve legs", e47); judge('rerun main', e47, EB)
for K, band, lb in ((2., (.10, .30), 'K 2, delta 0.10-0.30'), (3., (.10, .30), 'K 3, delta 0.10-0.30'),
                    (1.5, (.10, .30), 'K 1.5, delta 0.10-0.30'), (2., (.15, .25), 'K 2, delta 0.15-0.25')):
    print(f"\n=== 98 OI wall: {lb} ===")
    D = {k: ccwall(B['pos ' + k], K, band) for k in SLV}
    for k in SLV: ccsum(k, D[k][1])
    show(f"98 OI wall call ({lb})", with_cc(D), e47)
