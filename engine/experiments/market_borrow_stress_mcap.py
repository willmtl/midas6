"""Borrow stress weighted by market cap (user idea) vs the equal-weight count (market_borrow_stress.md). Same universe
(close >= $5, 20-session dollar volume >= $5M, previous session, IBorrowDesk fee known). Weighted hard-to-borrow share =
sum(w * [fee >= 5%]) / sum(w), w = market cap (SEC dei EntityCommonStockSharesOutstanding, usable 10 days after its date,
x previous raw close; 50M-5T sanity band), sqrt(market cap), and 20-session dollar volume (no SEC data needed).
Each -> 252-day z-score -> dip + stress rule (stress > IS 80th pct, ETF past 20 sessions < IS 33rd pct, hold 20,
no overlap, 2 bp a side) on IWM / QQQ / SPY + 300-draw circular-shift placebo; z quintiles vs next-20-session return.
Shortcut: tickers map to today's SEC CIK, so a reused ticker can get the wrong share count (band drops the worst).
  deck-stack exec backend -- timeout 4h python -W ignore -m engine.experiments.market_borrow_stress_mcap"""
import json, numpy as np, pandas as pd
from pathlib import Path
from engine.experiments.short_squeeze_warn import shares_out, cik_of

B = pd.read_parquet('engine/.cache/iborrowdesk/usa.parquet', columns=['ticker', 'date', 'fee'])
B['ticker'] = B.ticker.astype(str)
B = B.groupby(['ticker', 'date']).fee.max().reset_index()
G = sorted(p.stem for p in Path('engine/.cache/grouped').glob('*.parquet'))
g = pd.concat([pd.read_parquet(f'engine/.cache/grouped/{d}.parquet', columns=['ticker', 'open', 'close', 'volume']).assign(date=pd.Timestamp(d)) for d in G])
C = g.pivot_table(index='date', columns='ticker', values='close')
O = g.pivot_table(index='date', columns='ticker', values='open')
DV = (C * g.pivot_table(index='date', columns='ticker', values='volume')).rolling(20, 10).mean()
U = ((C >= 5) & (DV >= 5e6)).shift(1) == True
F = B.pivot_table(index='date', columns='ticker', values='fee').reindex(index=C.index, columns=C.columns).ffill(limit=3).where(U)
F = F.loc[:, F.notna().any()]
tks = list(F.columns); print('tickers in universe', len(tks), flush=True)
cmap = json.load(open('engine/.cache/sec_ticker_cik.json'))
SH = {}
for n, t in enumerate(tks):
    if n % 250 == 0: print('shares', n, len(SH), flush=True)
    c = cik_of(t, cmap)
    if c is None: continue
    s = shares_out(c)
    if len(s): s.index = s.index + pd.Timedelta(days=10); SH[t] = s[~s.index.duplicated(keep='last')]
print('tickers with SEC shares', len(SH), 'of', len(tks), flush=True)
SO = pd.DataFrame({t: s.reindex(s.index.union(F.index)).ffill().reindex(F.index) for t, s in SH.items()}).reindex(columns=F.columns).astype(float)
MC = (SO * C.shift(1).reindex(index=F.index, columns=F.columns)).astype(float).where(lambda x: (x >= 5e7) & (x <= 5e12))
W = {'equal weight (current)': F.notna().astype(float), 'market cap': MC, 'sqrt market cap': np.sqrt(MC),
     'dollar volume': DV.shift(1).reindex(index=F.index, columns=F.columns)}
H = (F >= 5).astype(float); S = {}
for k, w in W.items():
    w = w.where(F.notna())
    S[k] = (w * H).sum(1) / w.sum(1).replace(0, np.nan)
S = pd.DataFrame(S); S['mcap coverage'] = MC.notna().sum(1) / F.notna().sum(1)
S = S[F.notna().sum(1) >= 300]
S.to_csv('engine/reports/market_borrow_stress_mcap_rows.csv')
Z = ((S.drop(columns='mcap coverage') - S.rolling(252, 120).mean().shift(1)) / S.rolling(252, 120).std().shift(1)).drop(columns='mcap coverage', errors='ignore').dropna()
idx = Z.index; IS = idx < '2024-01-01'; n = len(idx)
def trades(sig, Ox, Cx, h=20):
    out, i = [], 0
    while i < n - h - 1:
        if sig[i]: out.append((i, Cx[i + h] / Ox[i + 1] - 1 - .0004)); i += h + 1
        else: i += 1
    return pd.Series([r for _, r in out], index=idx[[j for j, _ in out]], dtype=float)
rng = np.random.default_rng(0)
out = [f'mcap coverage median {S["mcap coverage"].median():.0%} of universe names; weighted htb share medians: ' +
       ', '.join(f'{k} {S[k].median():.1%}' for k in Z),
       'corr of z-scores with equal weight: ' + ', '.join(f'{k} {Z[k].corr(Z.iloc[:, 0]):.2f}' for k in Z)]
for etf in ('IWM', 'QQQ', 'SPY'):
    Ox, Cx = O[etf].reindex(idx).values, C[etf].reindex(idx).values
    past = pd.Series(Cx, index=idx).pct_change(20)
    dip = (past < past[IS].quantile(1 / 3)).values
    fwd = pd.Series(Cx, index=idx).shift(-20) / pd.Series(Ox, index=idx).shift(-1) - 1
    out.append(f'\n{etf}: dip alone median {trades(dip, Ox, Cx).median() * 100:+.2f}; all-days next-20 median {fwd.median() * 100:+.2f}')
    for k in Z:
        hot = (Z[k] > Z[k][IS].quantile(.8)).values
        r = trades(dip & hot, Ox, Cx); o = r.index >= '2024'
        pl = [trades(dip & np.roll(hot, rng.integers(120, n - 120)), Ox, Cx).median() for _ in range(300)]
        q = pd.qcut(Z[k], 5, labels=False); q5 = fwd[q == 4]
        out.append(f'  {k:24s} dip+stress n {len(r):2d} med {r.median() * 100:+5.2f} IS {r[~o].median() * 100:+5.2f} OOS n {o.sum()} {r[o].median() * 100:+5.2f} '
                   f'| placebo >= real {(np.array(pl) >= r.median()).mean():5.1%} | top quintile next 20 IS {q5[q5.index < "2024"].median() * 100:+5.2f} OOS {q5[q5.index >= "2024"].median() * 100:+5.2f}')
print('\n'.join(out)); open('engine/reports/market_borrow_stress_mcap.txt', 'w').write('\n'.join(out) + '\n')
