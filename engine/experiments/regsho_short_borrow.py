"""Reg SHO threshold-list shorts with real IBKR borrow (things_to_try: Reg SHO shorts with borrow, stops, call hedge).
Events: treated rows of regsho_threshold_breakout_rows.csv (Nasdaq name joins the threshold list within 5 sessions of a
20-session closing-high breakout). Short at the next open, cover at the close 20 sessions after the join (same window as r20).
Prices: whole-market grouped daily bars, adjusted here for splits inside the window (reverse splits are common on these names).
Borrow: engine.data.borrow() (IBorrowDesk/IBKR). At entry: the last row before the entry day (no look-ahead; before 2021-02 it is
the 09:30 snapshot of the prior day). Fee accrued daily (fee of the day, carried forward, /360, on the marked position).
Costs 20 bp a side. Variants:
  plain       short 20 sessions
  stop X      buy stop at entry x (1+X): exit at the open if it gaps past, else at the stop price (no extra slippage)
  call K      plus a long call at strike ~ spot x K, first expiration >= 30 days, bought at the 15:50 ask on the entry day and sold
              at the 15:50 bid on the exit day, or exercised (intrinsic at the close) if that is worth more; price >= $10 names only
IS <= 2023, OOS 2024+.
  deck-stack exec backend -- timeout 3h env THREADS=1 python -W ignore -m engine.experiments.regsho_short_borrow"""
import os, numpy as np, pandas as pd
from pathlib import Path
import engine.data as D

COST, STOPS, PKS = .002, (.15, .25, .40), (1.00, .90)
DTE = int(os.environ.get('DTE', 30))   # DTE=45: first expiration >= 45 days, adds the 1.10 strike, writes *_dte45 files
KS, OUT = ((1.15, 1.25, 1.40), 'regsho_short_borrow') if DTE == 30 else ((1.10, 1.15, 1.25), f'regsho_short_borrow_dte{DTE}')
E = pd.read_csv('engine/reports/regsho_threshold_breakout_rows.csv', parse_dates=['d'])
E = E[E.kind == 'treated'].reset_index(drop=True)
T = set(E.t)
G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet') if '2019-09-01' <= p.stem)
px = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet').query('ticker in @T').assign(date=pd.Timestamp(d)) for d in G])
px = {t: g.set_index('date').sort_index() for t, g in px.groupby('ticker')}
B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee', 'available'], filters=[('ticker', 'in', list(T))])
B = {t: g.groupby('date')[['fee', 'available']].max().sort_index() for t, g in B.groupby('ticker', observed=True)}   # several conids: max

def splits(t):
    old = sorted(Path('engine/.cache/splits').glob(f'{t}_*.parquet'))
    return pd.read_parquet(old[-1]) if old else D.splits(t)

def expirations(t):   # as swing_cc_fetch.expirations (that module reads swing_entry.csv on import)
    def build():
        x = D._theta_call(lambda c: c.option_list_expirations(symbol=t).to_pandas(), t)
        return pd.DataFrame({'expiration': pd.Series(dtype=str)}) if x is None else x
    return D._cached(f'expirations/{t}', build)

def q1550(t, d, e):   # as put_spread_leads.q1550 (importing that module runs its study)
    q = D.chain_5m(t, str(d.date()), str(e.date()))
    if q is None or not len(q): return None
    q = q[q.timestamp == pd.Timestamp(d).tz_localize('America/New_York') + pd.Timedelta('15h50min')]
    return q.pivot_table(index='strike', columns='right', values=['bid', 'ask'], aggfunc='last')

def call_leg(t, d0, d1, s_open, k, rt='C'):
    ex = pd.to_datetime(expirations(t).expiration).drop_duplicates().sort_values()
    e = ex[ex >= d0 + pd.Timedelta(days=DTE)]
    if not len(e) or e.iloc[0] > d0 + pd.Timedelta(days=DTE + 45): return None
    e = e.iloc[0]
    a = q1550(t, d0, e)
    if a is None or ('ask', rt) not in a: return None
    c = a.xs(rt, axis=1, level=1).dropna(subset=['ask']); c = c[c.ask > 0]
    if not len(c): return None
    kk = c.index[np.abs(c.index - s_open * k).argmin()]
    b = q1550(t, min(d1, e), e)
    bid = b[('bid', rt)].get(kk, np.nan) if b is not None and ('bid', rt) in b else np.nan
    return kk, c.ask[kk], bid, e

rows = []
for x in E.itertuples():
    p = px.get(x.t)
    if p is None or x.d not in p.index: continue
    i = p.index.get_loc(x.d)
    w = p.iloc[i + 1:i + 21][['open', 'high', 'close']].copy()
    if len(w) < 20 or (w.index[-1] - w.index[0]).days > 40: continue   # delisted / gap in the bars
    for s in splits(x.t).itertuples():   # restate pre-split prices in post-split units
        ed = pd.Timestamp(s.execution_date)
        if w.index[0] < ed <= w.index[-1]: w.loc[w.index < ed] *= s.split_from / s.split_to
    o, ex = w.open.iloc[0], w.close.iloc[-1]
    b = B.get(x.t)
    pre = b[(b.index < w.index[0]) & (b.index >= w.index[0] - pd.Timedelta(days=7))] if b is not None else None
    fee0, av0 = (pre.fee.iloc[-1], pre.available.iloc[-1]) if pre is not None and len(pre) else (np.nan, np.nan)
    fee = (b.fee.reindex(b.index.union(w.index)).ffill().reindex(w.index) if b is not None else pd.Series(np.nan, w.index)).fillna(fee0)
    days = np.diff(np.r_[w.index.values, (w.index[-1] + pd.Timedelta(days=1)).to_datetime64()]).astype('timedelta64[D]').astype(int)
    carry = (fee / 100 / 360 * days * w.close / o).cumsum()   # borrow paid through each session
    r = dict(t=x.t, d=x.d, d0=w.index[0], d1=w.index[-1], o=o, ex=ex, px=x.px, dtc=x.dtc, fee0=fee0, av0=av0, feemax=fee.max(), r20=x.r20, gross=-(ex / o - 1),
             plain=-(ex / o - 1) - carry.iloc[-1] - 2 * COST, worst_high=w.high.max() / o - 1)
    for st in STOPS:
        lvl, out = o * (1 + st), None
        for k, (d, y) in enumerate(w.iterrows()):
            if k and y.open >= lvl: out = (y.open, k); break
            if y.high >= lvl: out = (lvl, k); break
        px_out, k = out if out else (ex, len(w) - 1)
        r[f'stop{st:.2f}'] = -(px_out / o - 1) - carry.iloc[k] - 2 * COST
    rows.append(r)
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
print('share legs done', len(R), flush=True)

# call hedge on optionable >= $10 names (15:50 quotes cached by put_spread_leads for the 30-day expiration)
for n, x in enumerate(R[(R.px >= 10) & (R.d >= '2020-01-01')].itertuples()):
    d0, d1, o, c1 = x.d0, x.d1, x.o, x.ex
    for k in KS:
        try: leg = call_leg(x.t, d0, d1, o, k)
        except Exception as e: print('skip', x.t, x.d.date(), type(e).__name__, flush=True); leg = None
        if leg is None: continue
        kk, ask, bid, e = leg
        val = max(bid if np.isfinite(bid) else 0, c1 - kk, 0)   # exercise to cover the short when the bid is below intrinsic
        R.loc[x.Index, f'call{k:.2f}'] = x.plain + (val - ask) / o
        R.loc[x.Index, f'prem{k:.2f}'] = ask / o
        R.loc[x.Index, f'cap{k:.2f}'] = -((kk - o) / o + ask / o)   # max loss at expiry, before borrow/costs
    for k in PKS:   # plain long put instead of the short: P&L as % of the premium paid
        try: leg = call_leg(x.t, d0, d1, o, k, 'P')
        except Exception as e: print('skip put', x.t, x.d.date(), type(e).__name__, flush=True); leg = None
        if leg is None: continue
        kk, ask, bid, e = leg
        R.loc[x.Index, f'put{k:.2f}'] = max(bid if np.isfinite(bid) else 0, kk - c1, 0) / ask - 1
        R.loc[x.Index, f'pprem{k:.2f}'] = ask / o
R.to_csv(f'engine/reports/{OUT}_rows.csv', index=False)

def st(r):
    r = r.dropna()
    if len(r) < 3: return f'n {len(r)}'
    q, top = r.quantile([.05, .5]), max(1, len(r) // 20)
    return (f'n {len(r):3d} med {q[.5] * 100:+6.1f} win {(r > 0).mean():4.0%} mean {r.mean() * 100:+6.1f} ex-top5% '
            f'{r.sort_values().iloc[:-top].mean() * 100:+6.1f} p5 {q[.05] * 100:+6.1f} worst {r.min() * 100:+5.0f} best {r.max() * 100:+4.0f}')
fee_b = pd.cut(R.fee0, [-1, 1, 10, 50, 1e9], labels=['<=1%', '1-10%', '10-50%', '>50%'])
out = [f'events {len(E)} -> with 20 sessions of bars {len(R)}; % of P&L on entry notional, after borrow and 20 bp a side',
       f'IB row in the 7 days before entry: {R.fee0.notna().mean():.0%}; available > 0: {(R.av0 > 0).mean():.0%}; '
       f'entry fee median {R.fee0.median():.1f}% p90 {R.fee0.quantile(.9):.0f}%; fee went >= 2x entry fee while held: '
       f'{(R.feemax >= 2 * R.fee0.clip(lower=.5)).mean():.0%}',
       f'gross short (no costs) all {st(R.gross)}', 'entry fee bucket (plain):']
out += [f'  {b:>6s} {st(g.plain)}' for b, g in R.groupby(fee_b, observed=True)]
S = R[R.av0 > 0]
out.append(f'\nshortable at IB on entry (available > 0), n {len(S)}:')
for c in ['plain'] + [f'stop{s:.2f}' for s in STOPS]:
    out += [f'  {c:9s} all {st(S[c])}', f'  {"":9s} IS  {st(S[c][~S.oos])}', f'  {"":9s} OOS {st(S[c][S.oos])}']
out.append(f'  path: high reached +25% at some point in {(S.worst_high >= .25).mean():.0%}, +40% in {(S.worst_high >= .40).mean():.0%}, '
           f'+100% in {(S.worst_high >= 1).mean():.0%}')
H = R.dropna(subset=[f'call{KS[0]:.2f}'])
out.append(f'\ncall hedge (price >= $10, optionable, quotes found), n {len(H)}; plain on the same events:')
out += [f'  plain     all {st(H.plain)}', f'  {"":9s} OOS {st(H.plain[H.oos])}']
for k in KS:
    c = f'call{k:.2f}'
    out += [f'  {c:9s} all {st(H[c])}  premium med {H[f"prem{k:.2f}"].median() * 100:.1f}% max loss med {H[f"cap{k:.2f}"].median() * 100:+.1f}%',
            f'  {"":9s} IS  {st(H[c][~H.oos])}', f'  {"":9s} OOS {st(H[c][H.oos])}']
for k in PKS:
    c = f'put{k:.2f}'; P = R.dropna(subset=[c])
    out += [f'long put {k:.2f}x spot instead of the short (% of premium), n {len(P)}; premium med {P[f"pprem{k:.2f}"].median() * 100:.1f}% of spot; '
            f'short stock on the same events: med {P.plain.median() * 100:+.1f}%', f'  all {st(P[c])}', f'  IS  {st(P[c][~P.oos])}', f'  OOS {st(P[c][P.oos])}']
print('\n'.join(out)); open(f'engine/reports/{OUT}.txt', 'w').write('\n'.join(out) + '\n')
