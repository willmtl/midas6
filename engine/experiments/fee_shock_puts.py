"""Long puts on the fee-shock events (fee_shock_short.md / fee_shock_long.txt): after the IBKR fee first reaches 200% the
stock falls (20-session median -7.6%, price >= $10) but shorting loses because the fee is bigger than the fall. Options
price only about half the IBKR fee (borrow_put_screen_htb.md), so a put may keep the fall without paying the full borrow.
Events: fee_shock_short_rows.csv, price >= $10, one row per (ticker, date) at its highest F (100 or 200).
Entry: the 15:50 NBBO of the first session after the fee date (data.chain_day); expiration 30-60 DTE nearest 35; forward
from put-call parity at the strike with the smallest |C - P| (mid); Black-76 IV on that forward; puts nearest 0.30 and 0.50
delta, bid > 0. Buy at the ask. Exit: the 15:50 NBBO 20 sessions later, sell at the bid; no quote -> intrinsic on the raw
close. Also mid -> mid. % of premium. IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 5h env THETA_DIRECT=1 THREADS=1 python -W ignore -m engine.experiments.fee_shock_puts"""
import numpy as np, pandas as pd
from pathlib import Path
import engine.data as D
from engine.vol import implied_vol, bs_delta

E = pd.read_csv('engine/reports/fee_shock_short_rows.csv', parse_dates=['d'])
E = E[E.px >= 10].sort_values('F').drop_duplicates(['t', 'd'], keep='last')
E = E[E.d >= '2017-01-01'].reset_index(drop=True)
G = pd.DatetimeIndex(sorted(pd.Timestamp(p.stem) for p in Path('engine/.cache/grouped').glob('*.parquet')))
print('events', len(E), flush=True)

def raw_close(t, d):
    g = pd.read_parquet(f'engine/.cache/grouped/{d:%Y-%m-%d}.parquet', columns=['ticker', 'close'])
    x = g.close[g.ticker == t]
    return x.iloc[0] if len(x) else np.nan

rows = []
for k, e in E.iterrows():
    i = G.searchsorted(e.d, side='right')
    if i + 19 >= len(G): continue
    d0, d1 = G[i], G[i + 19]
    try: c = D.chain_day(e.t, d0)
    except Exception as x: print('skip', e.t, d0.date(), type(x).__name__, flush=True); continue
    if c is None or not len(c): continue
    c = c[(c.bid > 0) & (c.ask >= c.bid)].assign(mid=lambda x: (x.bid + x.ask) / 2, dte=lambda x: (x.expiration - d0).dt.days)
    c = c[c.dte.between(30, 60)]
    if not len(c): continue
    c = c[c.expiration == c.loc[(c.dte - 35).abs().idxmin(), 'expiration']]
    w = c.pivot_table(index='strike', columns='right', values='mid').dropna()
    if not len(w) or 'P' not in w: continue
    K0 = (w.C - w.P).abs().idxmin(); Fw = K0 + w.C[K0] - w.P[K0]; T = c.dte.iloc[0] / 365
    p = c[c.right == 'P'].copy()
    p['iv'] = implied_vol(p.mid, Fw, p.strike, T, 'P', hi=20)
    p['delta'] = bs_delta(Fw, p.strike, T, p.iv, 'P')
    p = p.dropna(subset=['delta'])
    if not len(p): continue
    try: c1 = D.chain_day(e.t, d1)
    except Exception: c1 = None
    s1 = raw_close(e.t, d1)
    r = dict(t=e.t, d=e.d, F=e.F, fee0=e.fee0, regsho=e.regsho, stock20=e.long20, S=Fw, iv=p.iv.median())
    for tgt in (.30, .50):
        q = p.loc[(p.delta + tgt).abs().idxmin()]
        m = c1[(c1.expiration == q.expiration) & (c1.strike == q.strike) & (c1.right == 'P')] if c1 is not None and len(c1) else []
        bid1, mid1 = (m.bid.iloc[0], (m.bid.iloc[0] + m.ask.iloc[0]) / 2) if len(m) and m.ask.iloc[0] > 0 else (max(q.strike - s1, 0),) * 2
        r[f'put{tgt:.2f}'] = bid1 / q.ask - 1
        r[f'mid{tgt:.2f}'] = mid1 / q.mid - 1
        r[f'spr{tgt:.2f}'] = (q.ask - q.bid) / q.mid
    rows.append(r)
    if len(rows) % 20 == 0: print(len(rows), 'of', k + 1, flush=True)
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
R.to_csv('engine/reports/fee_shock_puts_rows.csv', index=False)

def st(r):
    r = r.dropna()
    if len(r) < 5: return f'n {len(r)}'
    top = max(1, len(r) // 20)
    return (f'n {len(r):4d} med {r.median() * 100:+6.1f} win {(r > 0).mean():4.0%} ex-top5% {r.sort_values().iloc[:-top].mean() * 100:+6.1f} '
            f'worst {r.min() * 100:+5.0f} best {r.max() * 100:+5.0f}')
out = [f'events with a put quote {len(R)} of {len(E)}; median IV {R.iv.median():.0%}; median spread 0.30-delta {R["spr0.30"].median():.0%} of mid',
       '% of premium after 20 sessions; put = buy ask, sell bid; mid = mid to mid; stock20 = the stock long return (for reference)']
for name, S in [('fee >= 100%', R[R.F == 100]), ('fee >= 200%', R[R.F == 200]), ('fee >= 200%, on Reg SHO list', R[(R.F == 200) & (R.regsho == True)])]:
    out.append(f'\n{name}:')
    for col in ['put0.30', 'put0.50', 'mid0.30', 'mid0.50', 'stock20']:
        out += [f'  {col:8s} all {st(S[col])}', f'  {"":8s} IS  {st(S[col][~S.oos])}', f'  {"":8s} OOS {st(S[col][S.oos])}']
print('\n'.join(out)); open('engine/reports/fee_shock_puts.txt', 'w').write('\n'.join(out) + '\n')
