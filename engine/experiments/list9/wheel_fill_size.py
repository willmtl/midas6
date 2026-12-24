# Wheel at the contract count actually needed: displayed NBBO size at 15:50 vs the stack's order size (stack_orders.parquet,
# A+3D take 4x wait, ~$208k account). Cached ThetaData 5m chains only (no fetch). Per leg: does n fit in the displayed size;
# premium lost if the excess walks the book (excess filled 1 tick or a full spread worse); clipping: fill up to the displayed
# size at each 5m mark 15:50 then 15:55 at that mark's price (sizes assumed to refill between marks). Scale 1x/2x/5x/10x.
# Output: engine/reports/wheel_fill_size.txt
import os, numpy as np, pandas as pd
O = pd.read_parquet('engine/.cache/studies/stack_orders.parquet')
NY, rows, miss = 'America/New_York', [], 0
for (d, X), g in O.groupby(['d', 'X']):
    f = f'engine/.cache/chain5m/QQQ/{d:%Y%m%d}_{X:%Y%m%d}.parquet'
    if not os.path.exists(f): miss += len(g); continue
    q = pd.read_parquet(f); q['t'] = q.timestamp.dt.strftime('%H:%M')
    for _, o in g.iterrows():
        c = q[(q.right == o.right) & (q.strike == o.K)].set_index('t')
        if '15:50' not in c.index: miss += 1; continue
        px, sz = ('bid', 'bid_size') if o.side < 0 else ('ask', 'ask_size')
        a = c.loc['15:50']; sp = a.ask - a.bid
        if not (a.bid > 0 and a.ask > a.bid): miss += 1; continue
        late = c.loc[[t for t in c.index if '15:50' <= t <= '15:55']]
        late = late[(late.bid > 0) & (late.ask > late.bid)]
        for m in (1, 2, 5, 10):
            n = o.n * m; ex = max(0, n - a[sz]); left, got = n, 0.0
            for _, b in late.loc[[t for t in late.index if t >= '15:50']].iterrows():
                k = min(left, b[sz]); got += k * b[px]; left -= k
                if not left: break
            sgn = -o.side   # +1 sells (premium received), -1 buys
            rows.append(dict(d=d, sleeve=o.sleeve, kind=o.kind, side=o.side, m=m, n=n, size=a[sz], fits=n <= a[sz],
                             base=sgn * n * a[px] * 100,
                             tick=-ex * 0.01 * 100, wide=-ex * sp * 100,   # excess one tick / one spread worse (dollars)
                             clip_unfilled=left, clipd=sgn * (got - (n - left) * a[px]) * 100 if left < n else 0.0))
R = pd.DataFrame(rows); R['oos'] = R.d >= '2024-01-01'
out = [f'legs {len(O)}, no cached 15:50 quote {miss}; size = displayed NBBO size on our side at 15:50 (contracts)']
for m, g in R.groupby('m'):
    out.append(f'\n== scale {m}x (median order {g.n.median():.0f} contracts)')
    for s, h in g.groupby('sleeve'):
        prem = h.base.abs().sum()
        out.append(f'  {s:5s} legs {len(h):4d} fits {h.fits.mean():.0%} (IS {h[~h.oos].fits.mean():.0%} OOS {h[h.oos].fits.mean():.0%}) '
                   f'median size {h["size"].median():.0f} | excess 1 tick ${h.tick.sum():+,.0f} / 1 spread ${h.wide.sum():+,.0f} '
                   f'({h.wide.sum() / prem:+.2%} of premium ${prem:,.0f}) worst leg ${h.wide.min():+,.0f} | '
                   f'clip 15:50+15:55 unfilled legs {(h.clip_unfilled > 0).mean():.0%}, price change vs 15:50 ${h.clipd.sum():+,.0f}')
rl = R[(R.m == 1) & (R.sleeve == 'wheel')]
both = rl.groupby('d').filter(lambda g: (g.kind == 'close').any() and (g.kind == 'open').any())
out.append(f'\nwheel rolls (close + open same day) at 1x: {both.d.nunique()} days, days with a leg larger than displayed size '
           f'{both.groupby("d").fits.all().eq(False).sum()}')
print('\n'.join(out)); open('engine/reports/wheel_fill_size.txt', 'w').write('\n'.join(out) + '\n')
