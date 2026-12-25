"""Proper test of log 193's weak lead (short a squeeze after the peak), which was judged on one IS-picked config: walk-forward by
year over the full squeeze_fade grid (borrow fee and 0.2% slippage already in r; unborrowable days already skipped). Each year from
2021, pick the config with the best median on all earlier years (n >= 30) and trade it that year; also pick by mean ex-top 5%.
Tails: mean without the top 5%, without the best 3 trades, worst, ex-2021, ex-GME/AMC/BBBY; per-year results; the log 193/195
paper config (top-0.5% alarm, +40% in 10 days, close 25% under the 5-day high) by year. Reads squeeze_fade_rows.csv (no fetch).
  deck-stack exec backend -- python -u -W ignore -m engine.experiments.squeeze_fade_wf"""
import numpy as np, pandas as pd
OUT = 'engine/reports/squeeze_fade_wf'
K = ['alarm', 'L', 'g', 'trig', 'time', 'stop', 'target']

def stats(r, d, t):
    if not len(r): return 'n 0'
    s = r.sort_values(); top = s.iloc[:max(1, int(len(s) * .95))]
    return (f'n {len(r):4d} median {r.median():+6.1%} win {(r > 0).mean():4.0%} mean {r.mean():+6.1%} ex-top5% {top.mean():+6.1%} '
            f'ex-best3 {r.drop(r.nlargest(3).index).mean():+6.1%} worst {r.min():+6.1%} | ex-2021 median {r[d.dt.year != 2021].median():+6.1%} '
            f'ex-GME/AMC/BBBY median {r[~t.isin(["GME", "AMC", "BBBY"])].median():+6.1%}')

def ex5(s):
    return s.sort_values().iloc[:max(1, int(len(s) * .95))].mean()

if __name__ == '__main__':
    R = pd.read_csv(f'{OUT[:-3]}_rows.csv', parse_dates=['d']); R['y'] = R.d.dt.year
    out = [f'trades {len(R)}, configs {R.groupby(K).ngroups}, years {R.y.min()}-{R.y.max()}']
    for nm, f in (('median', 'median'), ('mean ex-top 5%', ex5)):
        wf, picks = [], []
        for y in range(2021, int(R.y.max()) + 1):
            tr = R[R.y < y].groupby(K).r.agg(['size', f]); tr = tr[tr['size'] >= 30]
            if not len(tr): continue
            c = tr[f if isinstance(f, str) else f.__name__].idxmax(); h = R[(R.y == y) & np.logical_and.reduce([R[k] == v for k, v in zip(K, c)])]
            wf.append(h); picks.append(f'    {y}: {" ".join(map(str, c))} -> median {h.r.median():+.1%} mean {h.r.mean():+.1%} (n {len(h)})')
        h = pd.concat(wf).reset_index(drop=True)
        out += [f'\nwalk-forward, pick by {nm} on earlier years'] + picks + ['  next-year ' + stats(h.r, h.d, h.t)]
    p = R[(R.alarm == 'q0.5%') & (R.L == 10) & (R.g == .4) & (R.trig == 'off25')]
    out.append('\nlog 193/195 paper setup (top-0.5% alarm, +40% in 10 days, off25), each exit config: IS | OOS median, OOS by year')
    for c, g in p.groupby(['time', 'stop', 'target']):
        out.append(f'  time {c[0]:2d} stop +{c[1]:.0%} target {c[2]:.0%}: {g.r[~g.oos].median():+6.1%} | {g.r[g.oos].median():+6.1%} '
                   f'(n {(~g.oos).sum()}/{g.oos.sum()})  ' + ' '.join(f'{y}:{z.r.median():+.0%}({len(z)})' for y, z in g.groupby('y')))
    txt = '\n'.join(out); open(f'{OUT}.txt', 'w').write(txt + '\n'); print(txt)
