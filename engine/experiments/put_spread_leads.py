"""Put debit spreads on the three bearish share leads (things_to_try follow-ups):
  regsho: Nasdaq Reg SHO threshold-list join after a breakout (regsho_threshold_breakout_rows.csv, treated, price >= $10).
          Entry the session after the join (list published after the close), hold 20 sessions. Control: same name 40 sessions earlier.
  pause:  down LULD/volatility pause (halt_resume_rows.parquet kind 'pause', reopen <= -5% vs pre-halt, pre >= $5).
          Entry 15:50 on the pause day, exit 15:50 next session (shares continued to the next close). Control: same name 21 sessions earlier.
  ipo150: IPO day 150 proxy (real lockup dates from 424B4 not collected). Entry 15:50 the session before listing + 150d, hold 5
          sessions (share window [0,+5]). Control: same name at day 120. Universe as ipo_lockup_shares.py.
Spread: long put nearest spot at the ask, short put nearest spot x 0.90 at the bid (15:50 ThetaData 5m NBBO); expiration: first
>= entry + 30 days (regsho), + 7 (pause), + 14 (ipo150). Exit: long at the bid, short at the ask at 15:50 on the exit session (or
the last session <= expiration). Spot = 15:50 put-call parity at the ATM strike. Event names without listed options are dropped.
P&L in % of debit. 2020+; IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 3h env THREADS=1 python -W ignore -m engine.experiments.put_spread_leads"""
import sys, numpy as np, pandas as pd
import engine.data as D
from engine.experiments.swing_wheel.swing_cc_fetch import expirations
NY, CAL = 'America/New_York', D.bars('QQQ').index
def sess(d, k=0):   # session k sessions after the first session >= d
    i = CAL.searchsorted(pd.Timestamp(d)) + k
    return CAL[i] if 0 <= i < len(CAL) else None
def q1550(t, d, e):
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    if q is None or not len(q): return None
    q = q[q.timestamp == pd.Timestamp(d).tz_localize(NY) + pd.Timedelta('15h50min')]
    return q.pivot_table(index='strike', columns='right', values=['bid', 'ask'], aggfunc='last')
def price(t, d0, d1, dte):
    ex = pd.to_datetime(expirations(t).expiration).drop_duplicates().sort_values()
    e = ex[ex >= d0 + pd.Timedelta(days=dte)]
    if not len(e) or e.iloc[0] > d0 + pd.Timedelta(days=dte + 45): return 'no expiration'
    e = e.iloc[0]; d1 = min(d1, CAL[CAL <= e][-1])
    a = q1550(t, d0, e)
    if a is None: return 'no entry quote'
    m = a[[('bid', 'C'), ('ask', 'C'), ('bid', 'P'), ('ask', 'P')]].dropna() if ('bid', 'C') in a and ('bid', 'P') in a else []
    m = m[(m[('ask', 'C')] > 0) & (m[('ask', 'P')] > 0)] if len(m) else m
    if not len(m): return 'no entry quote'
    mid = (m.bid + m.ask) / 2; par = mid.C - mid.P + mid.index   # S ~ C - P + K (no rates/dividends)
    k0 = (mid.C - mid.P).abs().idxmin(); s0 = par[k0]
    p = a.xs('P', axis=1, level=1).dropna(); p = p[(p.ask > 0)]
    kl = p.index[np.abs(p.index - s0).argmin()]
    ps = p[(p.index < kl) & (p.bid > 0)]
    if not len(ps): return 'no short leg'
    ks = ps.index[np.abs(ps.index - s0 * .9).argmin()]
    debit = p.ask[kl] - p.bid[ks]
    if not debit > 0: return 'bad debit'
    b = q1550(t, d1, e)
    if b is None or ('bid', 'P') not in b: return 'no exit quote'
    bp = b.xs('P', axis=1, level=1)
    if kl not in bp.index or ks not in bp.index: return 'no exit quote'
    val = bp.bid[kl] - bp.ask[ks]
    if not np.isfinite(val): return 'no exit quote'
    c = D.bars(t).close
    return dict(debit=debit / s0, width=(kl - ks) / s0, spr=(p.ask[kl] - p.bid[kl] + p.ask[ks] - p.bid[ks]) / s0, opt=val / debit - 1,
                stk=-(c.asof(d1) / c.asof(d0) - 1), dte=(e - d0).days, hold=(d1 - d0).days)
def events():
    E = []
    r = pd.read_csv('engine/reports/regsho_threshold_breakout_rows.csv', parse_dates=['d'])
    r = r[(r.kind == 'treated') & (r.px >= 10) & (r.d >= '2020-01-01')]
    for x in r.itertuples():
        d0 = sess(x.d, 1)
        if d0 is None or sess(x.d, 21) is None: continue
        E.append(('regsho', 'event', x.t, d0, sess(x.d, 21), 30)); c0 = sess(x.d, -39)
        E.append(('regsho', 'control', x.t, c0, sess(x.d, -19), 30))
    h = pd.read_parquet('engine/.cache/halt_resume_rows.parquet')
    h = h[(h.kind == 'pause') & (h.pre >= 5) & (h.re / h.pre - 1 <= -.05) & (h.d >= '2020-01-01')].drop_duplicates(['tk', 'd'])
    for x in h.itertuples():
        d0 = sess(x.d)
        if d0 is None or d0 != pd.Timestamp(x.d) or sess(x.d, 1) is None: continue
        E.append(('pause', 'event', x.tk, d0, sess(x.d, 1), 7))
        E.append(('pause', 'control', x.tk, sess(x.d, -21), sess(x.d, -20), 7))
    ipo = pd.read_parquet('engine/.cache/ipos_all.parquet')
    ipo = ipo[(ipo.security_type == 'CS') & ipo.primary_exchange.isin(['XNAS', 'XNYS']) & (ipo.currency_code == 'USD')]
    px = ipo.final_issue_price.fillna(ipo.highest_offer_price)
    ipo = ipo[(px >= 4) & (px != 10)].assign(ld=lambda x: pd.to_datetime(x.listing_date)).dropna(subset=['ld'])
    ipo = ipo[(ipo.ld >= '2019-06-01') & (ipo.ld <= '2026-05-31')].drop_duplicates('ticker')
    for t, ld in zip(ipo.ticker, ipo.ld):
        for kind, lag in (('event', 150), ('control', 120)):
            d0 = sess(ld + pd.Timedelta(days=lag), -1)
            if d0 is None or d0 < pd.Timestamp('2020-01-01') or sess(ld + pd.Timedelta(days=lag), 5) is None: continue
            E.append(('ipo150', kind, t, d0, sess(ld + pd.Timedelta(days=lag), 5), 14))
    return E
E = events(); print('legs', len(E), pd.Series([e[0] for e in E]).value_counts().to_dict(), flush=True)
rows, miss = [], []
E = [e + (i // 2 if e[0] != 'ipo150' else e[2],) for i, e in enumerate(E)]   # pair id: event and its control
for n, (lead, kind, t, d0, d1, dte, pid) in enumerate(sorted(E, key=lambda e: (e[3], e[2]))):
    try:
        c = D.bars(t).close
        if not c.asof(d0) >= 3: miss.append((lead, kind, 'price < $3 / no bars')); continue
        if not len(expirations(t)): miss.append((lead, kind, 'no options')); continue
        r = price(t, d0, d1, dte)
        if isinstance(r, str): miss.append((lead, kind, r)); continue
        rows.append(dict(lead=lead, kind=kind, t=t, d=d0, pid=pid, **r))
    except Exception as err: miss.append((lead, kind, 'error')); print('skip', t, d0.date(), str(err)[:80], file=sys.stderr, flush=True)
    if n % 50 == 0: print(n, lead, t, d0.date(), len(rows), flush=True)
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
R.to_csv('engine/reports/put_spread_leads_rows.csv', index=False)
def st(r):
    if len(r) < 3: return f'n {len(r)}'
    top = r.nlargest(max(1, len(r) // 20)).sum()
    return (f'n {len(r):3d} med {r.median() * 100:+6.1f} win {(r > 0).mean():.0%} mean {r.mean() * 100:+6.1f} '
            f'mean ex-top5% {(r.sum() - top) / (len(r) - max(1, len(r) // 20)) * 100:+6.1f} worst {r.min() * 100:+.0f} best {r.max() * 100:+.0f}')
M = pd.DataFrame(miss, columns=['lead', 'kind', 'why'])
out = ['opt = put spread P&L % of debit (ask/bid); stk = short stock same dates, % (no borrow cost). rows: all | IS <=2023 | OOS 2024+']
for lead, g in R.groupby('lead', sort=False):
    out.append(f'\n==== {lead}: skipped {M[M.lead == lead].groupby(["kind", "why"]).size().to_dict()}')
    for kind, h in g.groupby('kind'):
        out.append(f'  -- {kind}: debit {h.debit.median() * 100:.1f}% of spot, width {h.width.median() * 100:.1f}%, entry bid-ask both legs '
                   f'{h.spr.median() * 100:.1f}% of spot, dte {h.dte.median():.0f}d')
        for c in ('opt', 'stk'):
            out.append(f'     {c} all  {st(h[c])}\n     {c} IS   {st(h[c][~h.oos])}\n     {c} OOS  {st(h[c][h.oos])}')
    p = g[g.kind == 'event'].merge(g[g.kind == 'control'][['pid', 'opt']], on='pid', suffixes=('', '_c'))
    if len(p): out.append(f'  paired event - control (same name, n {len(p)}): opt median {(p.opt - p.opt_c).median() * 100:+.1f}, '
                          f'IS {(p.opt - p.opt_c)[~p.oos].median() * 100:+.1f} OOS {(p.opt - p.opt_c)[p.oos].median() * 100:+.1f}')
print('\n'.join(out))
open('engine/reports/put_spread_leads.txt', 'w').write('\n'.join(out) + '\n')
