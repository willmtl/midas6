"""Two short-stock leads re-tested with real IBKR borrow (engine.data.borrow(), IBorrowDesk):
  pause:  down LULD / volatility pause (halt_resume_rows.parquet kind 'pause', reopen 5-50% below the pre-halt price,
          pre >= $3). Short at the reopen price; cover at the 15:55 close (same day, no borrow charged) or the next close
          (one night of borrow). Costs 20 and 50 bp a side.
  ipo:    IPO day 150 (ipo_lockup_shares.py universe and dates): short at the close the session before listing + 150d, cover at
          the close 5 sessions later ([0,+5]); day 120 and 180 for comparison. Split-adjusted closes. Costs 20 bp a side.
Borrow at entry: the last row dated before the entry day, within 7 days (pause: the prior day; before 2021-02 rows are the 09:30
snapshot). Shortable = available > 0. Fee accrued per calendar day held (fee of the day carried forward, /360).
IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 2h env THREADS=1 python -W ignore -m engine.experiments.pause_ipo_short_borrow"""
import numpy as np, pandas as pd
import engine.data as D

def borrow_for(tks):
    b = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee', 'available'],
                        filters=[('ticker', 'in', sorted(set(tks)))])
    return {t: g.groupby('date')[['fee', 'available']].max().sort_index() for t, g in b.groupby('ticker', observed=True)}   # several conids: max

def at_entry(b, d):
    if b is None: return np.nan, np.nan
    pre = b[(b.index < d) & (b.index >= d - pd.Timedelta(days=7))]
    return (pre.fee.iloc[-1], pre.available.iloc[-1]) if len(pre) else (np.nan, np.nan)

def carry(b, d0, d1, fee0):   # borrow paid from d0 to d1 (calendar days), fee of each day carried forward
    days = pd.date_range(d0, d1 - pd.Timedelta(days=1))
    if not len(days): return 0.
    f = b.fee.reindex(b.index.union(days)).ffill().reindex(days) if b is not None else pd.Series(np.nan, days)
    return float(f.fillna(fee0).sum() / 100 / 360)

# ---- pause ----
X = pd.read_parquet('engine/.cache/halt_resume_rows.parquet')
X = X[(X.kind == 'pause') & (X.pre >= 3) & (X.re > 0)].copy()
X['m'] = X.re / X.pre - 1
X = X[(X.m <= -.05) & (X.m >= -.5)].dropna(subset=['eod']).reset_index(drop=True)
BP = borrow_for(X.tk)
CAL = D.bars('QQQ').index
P = []
for x in X.itertuples():
    b = BP.get(x.tk); fee0, av0 = at_entry(b, x.d)
    i = CAL.searchsorted(x.d); d1 = CAL[i + 1] if i + 1 < len(CAL) else None
    P.append(dict(tk=x.tk, d=x.d, m=x.m, fee0=fee0, av0=av0, day=-(x.eod / x.re - 1),
                  nxt=-(x.nxt / x.re - 1) - (carry(b, x.d, d1, fee0) if d1 is not None else np.nan)))
P = pd.DataFrame(P); P['oos'] = P.d >= '2024-01-01'

# ---- ipo ----
ipo = pd.read_parquet('engine/.cache/ipos_all.parquet')
ipo = ipo[(ipo.security_type == 'CS') & ipo.primary_exchange.isin(['XNAS', 'XNYS']) & (ipo.currency_code == 'USD')]
px = ipo.final_issue_price.fillna(ipo.highest_offer_price)
ipo = ipo[(px >= 4) & (px != 10)].assign(ld=lambda x: pd.to_datetime(x.listing_date)).dropna(subset=['ld'])
ipo = ipo[(ipo.ld >= '2019-06-01') & (ipo.ld <= '2026-05-31')].drop_duplicates('ticker')
BI = borrow_for(ipo.ticker)
iwm = D.bars('IWM', '2019-01-01')['adj_close']
I = []
for tk, ld in zip(ipo.ticker, ipo.ld):
    try: bb = D.bars(tk, f'{ld:%Y-%m-%d}')
    except Exception: continue
    c, raw = bb['adj_close'], bb['close']
    if len(c) < 32: continue
    b = BI.get(tk)
    for lag in (120, 150, 180):
        i = c.index.searchsorted(ld + pd.Timedelta(days=lag))
        if i < 11 or i + 5 >= len(c) or raw.iloc[i - 1] < 3: continue
        j0, j1 = c.index[i - 1], c.index[i + 5]
        fee0, av0 = at_entry(b, j0)
        stk = -(c[j1] / c[j0] - 1)
        I.append(dict(tk=tk, lag=lag, d=j0, fee0=fee0, av0=av0, days_listed=(j0 - ld).days, gross=stk,
                      net=stk - carry(b, j0, j1, fee0) - 2 * .002, hedged=stk + (iwm.asof(j1) / iwm.asof(j0) - 1) - carry(b, j0, j1, fee0) - 2 * .002))
I = pd.DataFrame(I); I['oos'] = I.d >= '2024-01-01'
pd.concat([P.assign(lead='pause'), I.assign(lead='ipo')]).to_csv('engine/reports/pause_ipo_short_borrow_rows.csv', index=False)

def st(r):
    r = r.dropna()
    if len(r) < 3: return f'n {len(r)}'
    q, top = r.quantile([.05, .5]), max(1, len(r) // 20)
    return (f'n {len(r):4d} med {q[.5] * 100:+6.2f} win {(r > 0).mean():4.0%} mean {r.mean() * 100:+6.2f} ex-top5% '
            f'{r.sort_values().iloc[:-top].mean() * 100:+6.2f} p5 {q[.05] * 100:+6.1f} worst {r.min() * 100:+5.0f}')
def split(name, r, oos):
    return [f'  {name:22s} all {st(r)}', f'  {"":22s} IS  {st(r[~oos])}', f'  {"":22s} OOS {st(r[oos])}']
def borrow_line(R):
    f = R.fee0.dropna()
    return (f'IB row in 7 days before entry {R.fee0.notna().mean():.0%}, available > 0 {(R.av0 > 0).mean():.0%}; entry fee median '
            f'{f.median():.2f}% p75 {f.quantile(.75):.1f}% p90 {f.quantile(.9):.1f}% >10% {(f > 10).mean():.0%} >50% {(f > 50).mean():.0%}')

out = ['% of entry price. short P&L: + = stock fell. IS <= 2023 | OOS 2024+',
       f'\n==== pause down 5-50%, n {len(P)}', borrow_line(P)]
S = P[P.av0 > 0]
out.append(f'shortable at IB (available > 0), n {len(S)}; all events for reference:')
for c, cost in (('day', .002), ('day', .005), ('nxt', .002), ('nxt', .005)):
    out += split(f'{c} {cost * 1e4:.0f}bp/side', S[c] - 2 * cost, S.oos)
out += split('nxt 20bp, all events', P.nxt - .004, P.oos)
out += split('nxt 20bp, not shortable', P.nxt[~(P.av0 > 0)] - .004, P.oos[~(P.av0 > 0)])
for lag in (150, 120, 180):
    R = I[I.lag == lag]; S = R[R.av0 > 0]
    out += [f'\n==== IPO day {lag} [0,+5], n {len(R)}', borrow_line(R),
            f'  days listed at entry median {R.days_listed.median():.0f}; no IB row for {R.fee0.isna().mean():.0%}']
    out += split('gross, all', R.gross, R.oos)
    out += split('net 20bp+borrow, shortable', S.net, S.oos)
    out += split('net, IWM-hedged, shortable', S.hedged, S.oos)
p = I[I.av0 > 0].pivot_table(index=['tk'], columns='lag', values='net').dropna(subset=[120, 150])
o = I[I.lag == 150].set_index('tk').oos.reindex(p.index)
out += ['\npaired day 150 - day 120 (same name, shortable both):'] + split('net diff', p[150] - p[120], o)
print('\n'.join(out)); open('engine/reports/pause_ipo_short_borrow.txt', 'w').write('\n'.join(out) + '\n')
