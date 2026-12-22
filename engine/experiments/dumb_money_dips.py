"""Dumb Money Live "What the Hell Do We Buy Now?" (youtube WbqaKKLNlaI): the only mechanical ideas in it.
 death  - "whenever people start mentioning the death cross, the market is going up": 50d SMA crosses under 200d
 dip    - "pour back into Nvidia, MU, chip/memory stocks that were completely destroyed": first close >=50% under the
          252d high (60-session cooldown), chips + BTC
Forward 3/10/40-session return after the event minus the same ticker's all-days mean (t on events); eras pre-2009 / 2009+.
Price data yfinance (no dividends). AMZN buy-and-hold is hindsight, not tested; dealer gamma refuted earlier (GEX)."""
import numpy as np
import pandas as pd
import yfinance as yf

H = (3, 10, 40)
IDX = ['^GSPC', '^IXIC', '^RUT', 'SPY', 'QQQ']
CHIPS = ['NVDA', 'MU', 'AMD', 'AVGO', 'TSM', 'INTC', 'QCOM', 'AMAT', 'LRCX', 'KLAC', 'MRVL', 'TXN', 'ADI', 'SMCI', 'BTC-USD']
px = yf.download(IDX + CHIPS, start='1950-01-01', auto_adjust=True, progress=False)['Close']


def study(name, events):
    """events: {ticker: DatetimeIndex}; prints excess forward returns by horizon and era."""
    rows = []
    for tk, ev in events.items():
        s = px[tk].dropna()
        for h in H:
            fwd = s.shift(-h) / s - 1
            base = fwd.mean()
            last = None   # keep a ticker's events >= h sessions apart (death-cross whipsaws overlap at 40d)
            for d in ev:
                if pd.notna(fwd.get(d)) and (last is None or s.index.get_loc(d) - last >= h):
                    rows.append(dict(tk=tk, d=d, h=h, x=fwd[d] - base))
                    last = s.index.get_loc(d)
    df = pd.DataFrame(rows)
    df['era'] = np.where(df.d.dt.year < 2009, 'pre-2009', '2009+')
    print(f'\n{name}: {df[df.h == H[0]].shape[0]} events')
    for (era, h), x in df.groupby(['era', 'h']):
        print(f'  {era:8s} {h:2d}d: n {len(x):4d} excess {100 * x.x.mean():+.2f}% t {x.x.mean() / x.x.std() * np.sqrt(len(x)):+.2f} '
              f'hit {(x.x > 0).mean():.0%}')
    return df


def cooldown(mask, gap=60):
    out, last = [], None
    for d in mask[mask].index:
        if last is None or (mask.index.get_loc(d) - mask.index.get_loc(last)) >= gap:
            out.append(d)
            last = d
    return pd.DatetimeIndex(out)


death = {}
for tk in IDX + CHIPS:
    s = px[tk].dropna()
    f, sl = s.rolling(50).mean(), s.rolling(200).mean()
    death[tk] = s.index[(f < sl) & (f.shift() >= sl.shift())]
d1 = study('death cross, indices', {k: death[k] for k in IDX})
d2 = study('death cross, chips + BTC', {k: death[k] for k in CHIPS})
dip = {}
for tk in CHIPS:
    s = px[tk].dropna()
    dip[tk] = cooldown(s <= 0.5 * s.rolling(252, min_periods=120).max())
d3 = study('chips/BTC >=50% under 252d high', dip)
print('\nlatest dip events:', {k: [f'{d:%Y-%m}' for d in v[-2:]] for k, v in dip.items() if len(v)})

# events cluster (all chips crash together; 5 indices cross together): t on monthly means; dip also vs Nasdaq
nq = px['^IXIC'].dropna()
for name, df in (('death indices', d1), ('death chips', d2), ('dip', d3)):
    if name == 'dip':
        df['nq'] = [nq.shift(-h).asof(d) / nq.asof(d) - 1 - (nq.shift(-h) / nq - 1).mean() for d, h in zip(df.d, df.h)]
    for (era, h), x in df.groupby(['era', 'h']):
        mo = x.d.dt.to_period('M').map(lambda p: p.ordinal)   # a 40d window spans ~2 months: keep months >= ceil(h/21) apart
        keep, lastm = set(), None
        for o in sorted(mo.unique()):
            if lastm is None or o - lastm >= -(-h // 21):
                keep.add(o); lastm = o
        x = x[mo.isin(keep)]
        m = x.groupby(x.d.dt.to_period('M')).x.mean()
        extra = ''
        if name == 'dip':
            r = (x.x - x.nq).groupby(x.d.dt.to_period('M')).mean()
            extra = f' | minus Nasdaq {100 * r.mean():+.2f}% t {r.mean() / r.std() * np.sqrt(len(r)):+.2f}'
        print(f'  {name:13s} {era:8s} {h:2d}d: months {len(m):3d} {100 * m.mean():+.2f}% t {m.mean() / m.std() * np.sqrt(len(m)):+.2f}{extra}')
