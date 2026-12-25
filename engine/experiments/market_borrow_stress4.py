"""Robustness of market_borrow_stress3 (dip + borrow stress -> buy ETF): (1) cut grid (stress z pct 70/80/90 x dip pct
25/33/50 x hold 10/20/40), (2) more ETFs, (3) VIX control: same rule with the VIX z-score instead of borrow stress, and
borrow stress when VIX is NOT high, (4) placebo: circular-shift the stress series by a random offset 500 times.
Cuts on IS (<= 2023). Non-overlapping trades, next open -> close h sessions later, 2 bp a side.
  deck-stack exec backend -- python -W ignore -m engine.experiments.market_borrow_stress4"""
import numpy as np, pandas as pd
S = pd.read_csv('engine/reports/market_borrow_stress_rows.csv', index_col=0, parse_dates=True)
zs = lambda s: (s - s.rolling(252, 120).mean().shift(1)) / s.rolling(252, 120).std().shift(1)
z = zs(S.htb).dropna(); idx = z.index; IS = idx < '2024-01-01'
v = pd.read_csv('engine/.cache/fred/VIXCLS.csv', index_col=0, parse_dates=True).iloc[:, 0]
v = pd.to_numeric(v, errors='coerce').reindex(idx, method='ffill')
vz = zs(v.shift(1)).reindex(idx)  # VIX close of the previous day, known at signal time
ETF = ['IWM', 'QQQ', 'SPY', 'DIA', 'MDY', 'XLF', 'XLK', 'XLI', 'XLY', 'XLE', 'XLV', 'XLB', 'XBI', 'SMH', 'KRE']
P = {}
for d in idx:
    g = pd.read_parquet(f'engine/.cache/grouped/{d:%Y-%m-%d}.parquet', columns=['ticker', 'open', 'close']).set_index('ticker')
    P[d] = g.reindex(ETF).stack()
P = pd.DataFrame(P).T

def trades(sig, O, C, h):
    out, i, s, n = [], 0, sig.values, len(idx)
    while i < n - h - 1:
        if s[i] and O.iloc[i + 1] > 0: out.append((idx[i], C.iloc[i + h] / O.iloc[i + 1] - 1 - .0004)); i += h + 1
        else: i += 1
    return pd.Series(dict(out), dtype=float)
def st(r):
    if len(r) < 3: return f'n {len(r)}'
    top = max(1, len(r) // 20); o = r.index >= '2024'
    return (f'n {len(r):3d} med {r.median() * 100:+5.2f} win {(r > 0).mean():4.0%} ex-best {r.sort_values().iloc[:-top].median() * 100:+5.2f} '
            f'| IS {r[~o].median() * 100:+5.2f} OOS n {o.sum()} {r[o].median() * 100:+5.2f}')
def OC(e): return P[(e, 'open')], P[(e, 'close')]
def dip(C, q=1 / 3):
    past = C / C.shift(20) - 1
    return past < past[IS].quantile(q)
out = []
out.append('(1) cut grid, IWM and QQQ, median per trade (n): stress pct x dip pct, hold 10 / 20 / 40')
for e in ('IWM', 'QQQ'):
    O, C = OC(e)
    for zq in (.7, .8, .9):
        for dq in (.25, 1 / 3, .5):
            sig = dip(C, dq) & (z > z[IS].quantile(zq))
            cells = []
            for h in (10, 20, 40):
                r = trades(sig, O, C, h); base = trades(dip(C, dq), O, C, h)
                cells.append(f'{r.median() * 100:+5.1f} ({len(r)}) vs dip {base.median() * 100:+4.1f}')
            out.append(f'  {e} stress>{zq:.0%} dip<{dq:.0%}: ' + ' | '.join(cells))
out.append('\n(2) other ETFs, hold 20, stress > IS 80th pct, dip < IS 33rd pct')
hot = z > z[IS].quantile(.8)
for e in ETF:
    O, C = OC(e)
    if C.isna().mean() > .1: out.append(f'  {e} missing'); continue
    out.append(f'  {e:4s} dip+stress {st(trades(dip(C) & hot, O, C, 20))}')
    out.append(f'  {"":4s} dip alone  {st(trades(dip(C), O, C, 20))}')
out.append('\n(3) VIX control, hold 20')
vhot = vz > vz[IS].quantile(.8)
out.append(f'  corr(stress z, VIX z) = {z.corr(vz):.2f}; overlap of high days {(hot & vhot).sum()} of {hot.sum()} stress / {vhot.sum()} VIX')
for e in ('IWM', 'QQQ', 'SPY'):
    O, C = OC(e); dp = dip(C)
    for name, sig in [('dip + VIX high', dp & vhot), ('dip + stress, VIX not high', dp & hot & ~vhot),
                      ('dip + VIX high, stress not high', dp & vhot & ~hot), ('dip + both', dp & hot & vhot)]:
        out.append(f'  {e} {name:32s} {st(trades(sig, O, C, 20))}')
out.append('\n(4) placebo: stress series circularly shifted by a random 120+ session offset, 500 draws, hold 20')
rng = np.random.default_rng(0)
for e in ('IWM', 'QQQ'):
    O, C = OC(e); dp = dip(C); real = trades(dp & hot, O, C, 20).median()
    meds = []
    for _ in range(500):
        k = rng.integers(120, len(idx) - 120)
        hz = pd.Series(np.roll(hot.values, k), index=idx)
        r = trades(dp & hz, O, C, 20)
        if len(r) >= 5: meds.append(r.median())
    meds = np.array(meds)
    out.append(f'  {e}: real median {real * 100:+.2f}; placebo median {np.median(meds) * 100:+.2f}, 95th pct {np.quantile(meds, .95) * 100:+.2f}; '
               f'share of placebos >= real {(meds >= real).mean():.1%} ({len(meds)} draws)')
print('\n'.join(out)); open('engine/reports/market_borrow_stress4.txt', 'w').write('\n'.join(out) + '\n')
