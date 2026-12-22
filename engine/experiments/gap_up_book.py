"""Standalone book for the gap-up survivor from gap_up_search.py: gap up (open > prev close) that closes in the
bottom 20% of its range (clv < 0.2) with VIX up on the day -> long, hold N days, else cash (no T-bill credit).
Checks: gap-specific? (same weak close on non-gap days), entry at gap-day close (MOC) vs next open,
cost 2 bps per round trip, placebo (random entry days, same count and hold), era splits, QQQ/IWM/DIA.
Run: deck-stack exec backend -- python -u engine/experiments/gap_up_book.py"""
import numpy as np, pandas as pd
import yfinance as yf

TICKS = ['SPY', 'QQQ', 'IWM', 'DIA']
raw = yf.download(TICKS + ['^VIX'], start='1993-01-01', auto_adjust=True, progress=False)
vix = raw['Close']['^VIX']
COST = 0.0002
ERAS = [('1993', '2008'), ('2009', '2019'), ('2020', '2026')]
rng = np.random.default_rng(0)


def frame(tk):
    d = pd.DataFrame({k: raw[c][tk] for k, c in [('o', 'Open'), ('h', 'High'), ('l', 'Low'), ('c', 'Close')]}).dropna()
    d['pc'] = d.c.shift()
    d['gap'] = d.o / d.pc - 1
    d['clv'] = (d.c - d.l) / (d.h - d.l).replace(0, np.nan)
    d['vixup'] = vix.reindex(d.index) > vix.reindex(d.index).shift()
    d['cc'] = d.c.pct_change()                      # close->close return of day t
    d['oc'] = d.c / d.o - 1
    d['co'] = d.o / d.pc - 1                        # overnight into day t
    return d


def book(d, sig, hold, entry='close'):
    """Daily returns of a long-only book: signal on day t, in the market t+1..t+hold (close entry),
    or from open t+1 (open entry: first day earns open->close only). Overlapping signals extend the hold."""
    s = sig.fillna(False).astype(bool).values
    n = len(d); pos = np.zeros(n); first = np.zeros(n, bool)
    for i in np.flatnonzero(s):
        j = slice(i + 1, min(i + 1 + hold, n))
        if entry == 'open' and pos[i + 1:i + 2].sum() == 0 and i + 1 < n: first[i + 1] = True
        pos[j] = 1
    r = np.where(first, d.oc.values, d.cc.values) * pos
    trades = np.diff(np.r_[0, pos]) > 0
    r = r - trades * COST
    return pd.Series(np.nan_to_num(r), index=d.index), pos


def stats(r, pos):
    yrs = len(r) / 252
    cagr = (1 + r).prod() ** (1 / yrs) - 1
    sh = r.mean() / r.std() * np.sqrt(252)
    eq = (1 + r).cumprod(); dd = (eq / eq.cummax().clip(lower=1) - 1).min()
    expo = pos.mean()
    return dict(cagr=cagr * 100, sharpe=sh, dd=dd * 100, expo=expo * 100, trades=int((np.diff(np.r_[0, pos]) > 0).sum()),
                ret_per_expo=cagr / expo * 100 if expo else np.nan)


def placebo(d, sig, hold, k=500):
    """Sharpe of random-entry books with the same number of signal days drawn from all days."""
    m = int(sig.sum()); out = []
    for _ in range(k):
        fake = pd.Series(False, index=d.index); fake.iloc[rng.choice(len(d) - hold - 1, m, replace=False)] = True
        r, p = book(d, fake, hold); out.append(r.mean() / r.std() * np.sqrt(252))
    return np.array(out)


pd.set_option('display.width', 200)
for tk in TICKS:
    d = frame(tk)
    weak = (d.clv < .2) & d.vixup
    sigs = {'gapup&weak': (d.gap > 0) & weak, 'nogap&weak': (d.gap <= 0) & weak, 'gapup&clv<0.2': (d.gap > 0) & (d.clv < .2)}
    rows = []
    bh = d.cc.fillna(0)
    rows.append(dict(rule='buy&hold', hold=0, entry='-', **stats(bh, np.ones(len(d)))))
    for name, sg in sigs.items():
        for hold in (3, 5):
            for entry in ('close', 'open'):
                r, p = book(d, sg, hold, entry)
                st = stats(r, p)
                for a, b in ERAS:
                    st[f'sh{a[2:]}'] = (lambda x: x.mean() / x.std() * np.sqrt(252))(r.loc[a:b])
                rows.append(dict(rule=name, hold=hold, entry=entry, **st))
    print(f'\n=== {tk} {d.index[0].date()}..{d.index[-1].date()} ===')
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    if tk == 'SPY':
        for hold in (3, 5):
            sg = sigs['gapup&weak']; r, p = book(d, sg, hold)
            pl = placebo(d, sg, hold); real = r.mean() / r.std() * np.sqrt(252)
            print(f'placebo hold {hold}: real Sharpe {real:.2f}, placebo mean {pl.mean():.2f} p95 {np.percentile(pl, 95):.2f}, p {(pl >= real).mean():.3f}')

# sensitivity on SPY: clv threshold x hold (close entry), Sharpe; neighbours should be close if the edge is real
d = frame('SPY')
print('\n=== SPY sensitivity: Sharpe by clv threshold x hold (gap up & VIX up) ===')
grid = {c: {h: stats(*book(d, (d.gap > 0) & (d.clv < c) & d.vixup, h))['sharpe'] for h in (1, 2, 3, 4, 5, 7, 10)} for c in (.1, .15, .2, .3, .4, .5)}
print(pd.DataFrame(grid).T.round(2).to_string())
# 2x leverage while in, cash earns 3m T-bill (^IRX), margin cost = T-bill + 1%
irx = yf.download('^IRX', start='1993-01-01', progress=False, multi_level_index=False)['Close'].reindex(d.index).ffill() / 100 / 252
for lev in (1, 2, 3):
    r, p = book(d, (d.gap > 0) & (d.clv < .2) & d.vixup, 3)
    r = lev * r + np.where(p > 0, -(lev - 1) * (irx + .01 / 252), irx).astype(float)
    print(f'lev {lev} + T-bill: ' + ' '.join(f'{k} {v:.2f}' for k, v in stats(pd.Series(np.nan_to_num(r), index=d.index), p).items()))
bh = d.cc.fillna(0)
print('SPY B&H: ' + ' '.join(f'{k} {v:.2f}' for k, v in stats(bh, np.ones(len(d))).items()))
