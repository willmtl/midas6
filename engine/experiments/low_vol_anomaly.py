"""Low-volatility anomaly (video 3OZULDiezUA, QuoteLinks, US stocks >= $100M, monthly sort on 3-year vol, 2014-2026:
calmest fifth 9.8%/yr, wildest fifth 3.7%/yr with a -55% drawdown, middle ~10%; 'lottery' stocks with vol >= 100%:
64% down a year later, median -25%). Whole-market Polygon grouped days 2017+ (filters as short_squeeze_52wh: ^[A-Z]{1,5}$,
close >= $3, void 252 sessions after a +-60% day). No market cap: 63-session median dollar volume >= $2M stands in for
the $100M floor (shortcut: a liquidity floor, not size; upgrade with a shares-outstanding feed). Vol = 252-session daily
std, annualised (3-year vol would leave only 2020+; run also on 756). Every 21 sessions, quintiles by vol, equal weight,
hold 21 sessions; holdings with a +-60% day in the window are dropped (unadjusted splits look like crashes). Tails: CAGR,
max DD, CAGR without the best 5% of months, halves 2018-21 / 2022+. Lottery: vol >= 100%, forward 252-session return."""
import glob
import numpy as np
import pandas as pd

fs = sorted(glob.glob('engine/.cache/grouped/*.parquet'))
C, V = {}, {}
for f in fs:
    g = pd.read_parquet(f)
    g = g[g.ticker.str.fullmatch(r'[A-Z]{1,5}')]
    if len(g) < 2000:
        continue
    g = g.drop_duplicates('ticker').set_index('ticker')
    d = pd.Timestamp(f[-18:-8])
    C[d], V[d] = g.close, g.volume
C, V = (pd.DataFrame(x).T.sort_index().astype('float32') for x in (C, V))
r = C / C.shift() - 1
big = r.abs() > 0.6
void = big.astype('float32').rolling(252, min_periods=1).max() > 0
dv = (C * V).rolling(63, min_periods=50).median()
F = 21
fwd = C.shift(-F) / C - 1
bad = big.astype('float32')[::-1].rolling(F, min_periods=1).max()[::-1].shift(-1) > 0
fwd = fwd.mask(bad)
out = [__doc__.split('\n')[0], '']


def stats(m, label):
    m = m.dropna()
    yrs = len(m) * F / 252
    eq = (1 + m).cumprod()
    cagr = eq.iloc[-1] ** (1 / yrs) - 1
    dd = (eq / eq.cummax() - 1).min()
    k = max(1, int(len(m) * 0.05))
    ex = (1 + m.sort_values().iloc[:-k]).prod() ** (1 / yrs) - 1
    return f"  {label:<14} CAGR {cagr*100:+6.1f}% maxDD {dd*100:6.1f}% CAGR w/o best 5% months {ex*100:+6.1f}% n {len(m)}"


for L in (252, 756):
    vol = r.mask(big).rolling(L, min_periods=int(L * 0.9)).std() * np.sqrt(252)
    ok = (C >= 3) & ~void & (dv >= 2e6) & vol.notna()
    dates = C.index[L::F]
    rows = []
    for d in dates:
        s = pd.DataFrame({'v': vol.loc[d], 'f': fwd.loc[d]})[ok.loc[d]].dropna()
        if len(s) < 500:
            continue
        s['q'] = pd.qcut(s.v.rank(method='first'), 5, labels=False)
        rows.append(s.groupby('q').f.mean().rename(d))
    Q = pd.DataFrame(rows)
    Q['low-high'] = Q[0] - Q[4]
    out.append(f"== vol lookback {L} sessions, {Q.index[0]:%Y-%m} .. {Q.index[-1]:%Y-%m}")
    for era, sub in [('all', Q), ('2018-21', Q[Q.index < '2022']), ('2022+', Q[Q.index >= '2022'])]:
        out.append(f" {era}")
        for c, lab in [(0, 'Q1 calmest'), (1, 'Q2'), (2, 'Q3'), (3, 'Q4'), (4, 'Q5 wildest'), ('low-high', 'Q1-Q5')]:
            out.append(stats(sub[c], lab))
    out.append('')

vol = r.mask(big).rolling(252, min_periods=227).std() * np.sqrt(252)
ok = (C >= 3) & ~void & (dv >= 2e6) & vol.notna()
f252 = (C.shift(-252) / C - 1).mask(big.astype('float32')[::-1].rolling(252, min_periods=1).max()[::-1].shift(-1) > 0)
lot = []
for d in C.index[252:-252:F]:
    s = pd.DataFrame({'v': vol.loc[d], 'f': f252.loc[d]})[ok.loc[d]].dropna()
    lot.append(s.assign(lot=s.v >= 1.0, d=d))
lot = pd.concat(lot)
out.append("== lottery (vol >= 100%) vs rest, forward 252 sessions (monthly samples, overlapping)")
for name, g in lot.groupby('lot'):
    out.append(f"  {'lottery' if name else 'rest':<8} n {len(g):7d} down {(g.f < 0).mean()*100:4.0f}% median {g.f.median()*100:+6.1f}% "
               f"mean {g.f.mean()*100:+6.1f}% P>+100% {(g.f > 1).mean()*100:4.1f}%")
txt = '\n'.join(out)
print(txt)
open('engine/reports/low_vol_anomaly.txt', 'w').write(txt + '\n')
